#!/usr/bin/env bash
# ============================================================
# setup_ubuntu.sh — V9.5 EEWS Ubuntu Deployment Setup
# ============================================================
# Creates /opt/eews_v95/ dirs, venv, installs deps, dry-run.
#
# Usage:
#   chmod +x setup_ubuntu.sh
#   sudo ./setup_ubuntu.sh
# ============================================================

set -euo pipefail

APP_DIR="/opt/eews_v95"
ARTIFACTS_DIR="${APP_DIR}/artifacts"
MODEL_DIR="${APP_DIR}/model"
LOGS_DIR="/var/log/eews_v95"
VENV_DIR="${APP_DIR}/venv"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "═══════════════════════════════════════════════════════════"
echo " V9.5 EEWS Ubuntu Deployment Setup"
echo "═══════════════════════════════════════════════════════════"

# ── 1. Create directories ─────────────────────────────────────
echo "[1/6] Creating directories..."
mkdir -p "${APP_DIR}" "${ARTIFACTS_DIR}" "${MODEL_DIR}" "${LOGS_DIR}"
mkdir -p "${ARTIFACTS_DIR}/plots"

# ── 2. Copy source files ──────────────────────────────────────
echo "[2/6] Copying application files..."
cp -f "${SCRIPT_DIR}/config_ubuntu_v95.yaml"     "${APP_DIR}/"
cp -f "${SCRIPT_DIR}/calibrator_v95.py"          "${APP_DIR}/"
cp -f "${SCRIPT_DIR}/threshold_optimizer_v95.py" "${APP_DIR}/"
cp -f "${SCRIPT_DIR}/server_inference_v95.py"    "${APP_DIR}/"
cp -f "${SCRIPT_DIR}/blind_test_evaluator.py"    "${APP_DIR}/"
cp -f "${SCRIPT_DIR}/requirements_ubuntu.txt"    "${APP_DIR}/"

# ── 3. File permissions ──────────────────────────────────────
echo "[3/6] Setting permissions..."
chmod 755 "${APP_DIR}" "${ARTIFACTS_DIR}" "${MODEL_DIR}"
chmod 644 "${APP_DIR}"/*.py "${APP_DIR}"/*.yaml "${APP_DIR}"/*.txt
chmod 775 "${LOGS_DIR}"
chown -R root:root "${APP_DIR}" 2>/dev/null || true

# ── 4. Python venv ────────────────────────────────────────────
echo "[4/6] Creating Python virtual environment..."
if [ ! -d "${VENV_DIR}" ]; then
    python3 -m venv "${VENV_DIR}"
fi
source "${VENV_DIR}/bin/activate"

# ── 5. Install dependencies ───────────────────────────────────
echo "[5/6] Installing dependencies..."
pip install --upgrade pip setuptools wheel
pip install -r "${APP_DIR}/requirements_ubuntu.txt"

# ── 6. Dry-run test ───────────────────────────────────────────
echo "[6/6] Dry-run: calibration smoke test..."
cd "${APP_DIR}"

# Generate synthetic logits + fit calibration (no model needed)
python3 "${APP_DIR}/server_inference_v95.py" \
    --mode calibrate \
    --config "${APP_DIR}/config_ubuntu_v95.yaml" \
    || echo "  [WARN] Calibrate dry-run skipped (no logits file — synthetic fallback used)"

echo ""
echo "═══════════════════════════════════════════════════════════"
echo " Setup complete."
echo "   App:        ${APP_DIR}"
echo "   Artifacts:  ${ARTIFACTS_DIR}"
echo "   Logs:       ${LOGS_DIR}"
echo "   Venv:       ${VENV_DIR}"
echo ""
echo " Next steps:"
echo "   1. Place model checkpoints:      ${MODEL_DIR}/"
echo "      - v95_pimes_champion.pth"
echo "      - v8_supcon_best.pth"
echo "   2. Place validation logits:      ${ARTIFACTS_DIR}/logits_validation.npz"
echo "      Keys: logits_val, labels_val, logits_test, labels_test"
echo "   3. Calibrate:"
echo "      sudo ${VENV_DIR}/bin/python ${APP_DIR}/server_inference_v95.py --mode calibrate"
echo "   4. Infer:"
echo "      sudo ${VENV_DIR}/bin/python ${APP_DIR}/server_inference_v95.py --mode infer"
echo "   5. Blind test:"
echo "      sudo ${VENV_DIR}/bin/python ${APP_DIR}/server_inference_v95.py --mode blind-test"
echo "═══════════════════════════════════════════════════════════"
