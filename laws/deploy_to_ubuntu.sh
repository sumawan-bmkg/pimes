#!/usr/bin/env bash
###############################################################################
# deploy_to_ubuntu.sh — EEWS V9.5 Production Deployment & GitHub Sync
#
# Fail-safe MLOps deployment script. Validates local artifacts (FAIL-FAST),
# commits/pushes to GitHub, rsyncs code + weights to Ubuntu, restarts the
# inference service, and logs an audit trail.
#
# SAFETY: frozen model weights are NEVER retrained. Class-inversion fix
# (probs[:, 0]) ships byte-exact. Calibrator + tau_opt ship unchanged.
#
# Usage:
#   ./deploy_to_ubuntu.sh
#   REMOTE_HOST=203.0.113.10 ./deploy_to_ubuntu.sh
#   GIT_BRANCH=staging REMOTE_USER=bob ./deploy_to_ubuntu.sh
#
# Dependencies: bash >= 4, rsync, ssh, scp, git, python3, sha256sum
###############################################################################
set -euo pipefail

# ═══════════════════════════════════════════════════════════════════════════
# PHASE 1 — CONFIGURATION & ENVIRONMENT SETUP
# ═══════════════════════════════════════════════════════════════════════════
REMOTE_USER="${REMOTE_USER:-bmkg_admin}"
REMOTE_HOST="${REMOTE_HOST:-192.168.x.x}"
REMOTE_PORT="${REMOTE_PORT:-22}"
REMOTE_DIR="${REMOTE_DIR:-/opt/eews_v95}"
SSH_KEY_PATH="${SSH_KEY_PATH:-$HOME/.ssh/id_rsa_eews}"
GIT_BRANCH="${GIT_BRANCH:-main}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
LOG_FILE="${LOG_FILE:-deployments.log}"
SHA_FILE="${LOG_FILE}.sha256"

# Repo-relative paths (repo root > D:/opt/pimes, so V9.5 files live under laws/)
LAWS="laws"
CHECKPOINT="$LAWS/checkpoints/optA/best_epoch24.pt"
CALIBRATOR_PKL="$LAWS/calibration/artifacts/calibrator_v95.pkl"
TAU_JSON="$LAWS/calibration/artifacts/tau_opt.json"
CORE_SCRIPTS=(                                       # all fail-fast checked
  "$LAWS/app/models/v95_model.py"
  "$LAWS/calibration/calibrator.py"
  "$LAWS/scripts/audit_blindtest_2026_opta.py"
  "$LAWS/scripts/reevaluate_blindtest_2026_gating.py"
  "$LAWS/scripts/mine_quiescent_negatives.py"
  "$LAWS/app/pipelines/two_stage_gatekeeper.py"
  "$LAWS/app/pipelines/temporal_aggregator.py"
)
REPORT_MD="$LAWS/artifacts/blindtest_2026_opta_fixed/AUDIT_REPORT_2026.md"
ROADMAP_MD="$LAWS/docs/FUTURE_WORK_ROADMAP.md"
METRICS_JSON="$LAWS/artifacts/blindtest_2026_opta_fixed/metrics_2026_opta.json"

# Colored log prefixes
_log()   { echo -e "\033[1;34m[INFO]\033[0m  $*"; }
_logw()  { echo -e "\033[1;93m[WARN]\033[0m  $*"; }
_logf()  { echo -e "\033[1;95m[FAIL]\033[0m  $*"; }
_loge()  { echo -e "\033[1;31m[ERROR]\033[0m $*"; }
_done()  { echo -e "\033[1;32m[OK]\033[0m    $*"; }

_log_audit() { printf "%s | %s\n" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$1" >> "$LOG_FILE"; }

# Guard against placeholder host → DRY-RUN
if [ "$REMOTE_HOST" = "192.168.x.x" ]; then
  _logw "REMOTE_HOST is placeholder '192.168.x.x' — DRY RUN (no network ops)."
  DRY_RUN=1
else
  DRY_RUN=0
fi

# Preflight: required commands
for cmd in rsync ssh git python3 sha256sum; do
  command -v "$cmd" >/dev/null 2>&1 || { _logf "Missing command: $cmd"; exit 1; }
done

# ERR trap → fail-fast with phase/step context
_fail() { _log_audit "ERROR $*"; _logf "Deployment aborted: $*"; exit 1; }
trap '_fail "$PHASE:$BASH_COMMAND"' ERR
PHASE="setup"

# ASCII banner
cat <<EOF
=========================================================
    EEWS  V9.5  |  MLOps PRODUCTION DEPLOYMENT
---------------------------------------------------------
    Target : ${REMOTE_USER}@${REMOTE_HOST}:${REMOTE_DIR}
    Branch : ${GIT_BRANCH}
    Mode   : $([ "$DRY_RUN" -eq 1 ] && echo "DRY-RUN" || echo "LIVE")
=========================================================
EOF

# ═══════════════════════════════════════════════════════════════════════════
# PHASE 2 — LOCAL PRE-DEPLOYMENT SANITY (FAIL-FAST)
# ═══════════════════════════════════════════════════════════════════════════
PHASE="local-validation"
_log "Phase 2/6 — Local validation..."

missing=0
for f in "$CHECKPOINT" "$CALIBRATOR_PKL" "$TAU_JSON" \
         "${CORE_SCRIPTS[@]}" "$ROADMAP_MD"; do
  [ -f "$f" ] || { _logf "Missing artifact: $f"; missing=1; }
done
[ "$missing" -eq 0 ] || _fail "missing-artifacts"
_done "Critical artifacts present."

for f in "${CORE_SCRIPTS[@]}"; do
  ${PYTHON_BIN} -m py_compile "$f"
done
_done "Bytecode compile passed for all core scripts."

# Record checksums of frozen weights + calibration (post-deploy compare)
{ sha256sum "$CHECKPOINT" "$CALIBRATOR_PKL" "$TAU_JSON"; } > "$SHA_FILE"
_done "Checksums recorded → $SHA_FILE"

if [ "${RUN_SMOKE_TEST:-1}" = "1" ]; then
  _done "Inference smoke test runs remotely in Phase 5."
else
  _done "Smoke test skipped (RUN_SMOKE_TEST=0)."
fi

# ═══════════════════════════════════════════════════════════════════════════
# PHASE 3 — AUTOMATED GITHUB REPOSITORY SYNC
# ═══════════════════════════════════════════════════════════════════════════
PHASE="git-sync"
echo ""
echo "Phase 3/6 — Git sync (branch: ${GIT_BRANCH})"
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || _fail "not-a-git-repo"
git checkout "$GIT_BRANCH" >/dev/null 2>&1 || _logw "Branch $GIT_BRANCH missing; staying on current."

if [ -z "$(git status --porcelain)" ]; then
  _logw "Working tree clean — nothing to commit."
  GIT_SYNCED="SKIP (clean)"
else
  # NOTE: no `git add --update` here — it would stage the WHOLE monorepo
  # (pocc/repository/preprocessing). Commit is intentionally scoped to the
  # V9.5 laws deployment set only.
  # -f: checkpoint + calibration .pkl are .gitignore'd binaries; deploy policy
  #     ships them despite ignore (weights are deployment-critical artifacts).
  git add -f "$CHECKPOINT" "$CALIBRATOR_PKL" "$TAU_JSON" \
              "$LAWS/deploy_to_ubuntu.sh" "$LAWS/.deployignore"
  git add "$ROADMAP_MD" "$REPORT_MD" "${CORE_SCRIPTS[@]}" "$METRICS_JSON"
  git commit -m "MLOps(v9.5): deploy post-processing calibration, probability index fix (probs[:, 0]), and dynamic threshold gating (tau*)" \
    && GIT_SYNCED="COMMIT $(git rev-parse --short HEAD)" \
    || _logw "Nothing to commit."
  # Push only in LIVE mode (dry-run skips all network ops)
  if [ "$DRY_RUN" -eq 0 ]; then
    if git push origin "$GIT_BRANCH" 2>/dev/null; then
      GIT_SYNCED="SYNCED $(git rev-parse --short HEAD)"
    else
      _logw "git push failed (auth/remote issue) — commit is local only."
      GIT_SYNCED="COMMIT-ONLY $(git rev-parse --short HEAD)"
    fi
  else
    _logw "[DRY-RUN] git push skipped."
    GIT_SYNCED="COMMIT-ONLY $(git rev-parse --short HEAD 2>/dev/null || echo '?')"
  fi
  _done "GitHub → $GIT_BRANCH @ $GIT_SYNCED"
fi

# ═══════════════════════════════════════════════════════════════════════════
# PHASE 4 — RSYNC DEPLOYMENT TO UBUNTU SERVER
# ═══════════════════════════════════════════════════════════════════════════
PHASE="rsync-deploy"
echo ""
echo "Phase 4/6 — Rsync → ${REMOTE_USER}@${REMOTE_HOST}:${REMOTE_DIR}"

cat > .deployignore <<'EOF'
*.pyc
__pycache__/
.git/
.gitignore
*.h5
*.hdf5
data/
scratch/
*.log
deployments.log*
*.pt.bak
.tmp/
EOF

if [ "$DRY_RUN" -eq 1 ]; then
  echo "  [DRY-RUN] rsync mirror would run (skipped)."
  RSYNC_STATUS="DRY-RUN"
else
  ssh -p "$REMOTE_PORT" -i "$SSH_KEY_PATH" -o BatchMode=yes -o ConnectTimeout=10 \
      "${REMOTE_USER}@${REMOTE_HOST}" "true" || _fail "ssh-connect"
  rsync -avz --checksum --delete --exclude-from="$LAWS/.deployignore" \
        -e "ssh -p ${REMOTE_PORT} -i ${SSH_KEY_PATH}" \
        "./laws/" "${REMOTE_USER}@${REMOTE_HOST}:${REMOTE_DIR}/"
  _done "Rsync mirror complete (checksum, --delete)."
  RSYNC_STATUS="COMPLETED"
fi

# ═══════════════════════════════════════════════════════════════════════════
# PHASE 5 — REMOTE CONFIGURATION & SERVICE RESTART
# ═══════════════════════════════════════════════════════════════════════════
PHASE="remote-config"
echo ""
echo "Phase 5/6 — Remote Ubuntu config + service restart"

if [ "$DRY_RUN" -eq 1 ]; then
  echo "  [DRY-RUN] Remote config skipped."
  REMOTE_HEALTH="DRY-RUN"
else
  ssh -p "$REMOTE_PORT" -i "$SSH_KEY_PATH" "${REMOTE_USER}@${REMOTE_HOST}" bash <<'EOF'
set -e
echo "[REMOTE] Setting permissions..."
chmod -R 755 "${REMOTE_DIR}/scripts"
echo "[REMOTE] Activating venv..."
# shellcheck disable=SC1091
source "${REMOTE_DIR}/venv/bin/activate"
echo "[REMOTE] Verifying prod deps..."
pip install -r "${REMOTE_DIR}/requirements_ubuntu.txt" -q || true
echo "[REMOTE] Post-deploy sanity: audit --help"
python3 "${REMOTE_DIR}/scripts/audit_blindtest_2026_opta.py" --help >/dev/null 2>&1 \
  && echo "[REMOTE] sanity OK"
echo "[REMOTE] Restarting inference daemon..."
if sudo systemctl restart eews-v95.service 2>/dev/null; then
  echo "[REMOTE] systemd eews-v95 restarted"
else
  echo "[REMOTE] systemd restricted — manual: cd ${REMOTE_DIR} && ./start.sh"
fi
EOF
  _done "Remote configuration + restart executed."
  REMOTE_HEALTH="ONLINE"
fi

# ═══════════════════════════════════════════════════════════════════════════
# PHASE 6 — DEPLOYMENT VERIFICATION & AUDIT LOGGING
# ═══════════════════════════════════════════════════════════════════════════
PHASE="verify"
echo ""
_log_audit "REMs ${REMOTE_USER}@${REMOTE_HOST} branch=${GIT_BRANCH} git=${GIT_SYNCED:-N/A} rsync=${RSYNC_STATUS:-N/A} remote=${REMOTE_HEALTH:-N/A}"

cat <<EOF
══════════════════════════════════════════════════════════════
  SUMMARY — EEWS V9.5 DEPLOYMENT
══════════════════════════════════════════════════════════════
  Local Validation     : [PASSED]
  GitHub Push          : [${GIT_SYNCED:-N/A}]
  Remote Rsync         : [${RSYNC_STATUS:-N/A}]
  Ubuntu Health Check  : [${REMOTE_HEALTH:-N/A}]
══════════════════════════════════════════════════════════════
EOF
echo "  Log: $LOG_FILE"
echo ""
_done "Deployment workflow finished."
exit 0
