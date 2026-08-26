#!/usr/bin/env bash
# ============================================================
# setup_blindtest_ubuntu.sh — Ubuntu Deployment for
# V9.5 Blind-Test 2026 Audit Package
# ============================================================
# Creates /opt/eews_v95/blindtest/, venv, installs deps,
# runs calibration + blind-test evaluation.
#
# Usage:
#   chmod +x setup_blindtest_ubuntu.sh
#   sudo ./setup_blindtest_ubuntu.sh
# ============================================================

set -euo pipefail

APP_DIR="/opt/eews_v95/blindtest"
LOGS_DIR="/var/log/eews_v95"
VENV_DIR="${APP_DIR}/venv"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "═══════════════════════════════════════════════════════════"
echo " V9.5 Blind-Test 2026 — Ubuntu Deployment"
echo "═══════════════════════════════════════════════════════════"

# ── 1. Create directories ─────────────────────────────────────
echo "[1/6] Creating directories..."
mkdir -p "${APP_DIR}/scripts" "${APP_DIR}/artifacts" \
         "${APP_DIR}/plots" "${APP_DIR}/docs" "${LOGS_DIR}"

# ── 2. Copy files ─────────────────────────────────────────────
echo "[2/6] Copying application files..."
cp -rf "${SCRIPT_DIR}/scripts"/*    "${APP_DIR}/scripts/"
cp -rf "${SCRIPT_DIR}/artifacts"/*  "${APP_DIR}/artifacts/"
cp -rf "${SCRIPT_DIR}/plots"/*      "${APP_DIR}/plots/" 2>/dev/null || true
cp -rf "${SCRIPT_DIR}/docs"/*       "${APP_DIR}/docs/"
cp -f  "${SCRIPT_DIR}/config_ubuntu_v95.yaml" "${APP_DIR}/"
cp -f  "${SCRIPT_DIR}/requirements_ubuntu.txt" "${APP_DIR}/"

# ── 3. Permissions ────────────────────────────────────────────
echo "[3/6] Setting permissions..."
chmod 755 "${APP_DIR}" "${APP_DIR}/scripts" "${APP_DIR}/artifacts"
chmod 644 "${APP_DIR}/scripts"/*.py "${APP_DIR}"/*.yaml "${APP_DIR}"/*.txt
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

# ── 6. Run pipeline ───────────────────────────────────────────
echo "[6/6] Running blind-test pipeline..."
cd "${APP_DIR}/scripts"

# Path fix: script expects Windows paths — remap via env overrides
export DATA_ROOT="${DATA_ROOT:-}"
export V95_CKPT="${V95_CKPT:-}"
export PRIORS_DIR="${PRIORS_DIR:-}"

# Note: model checkpoint + 2026 data must be placed:
#   cp v95_pimes_champion.pth /opt/eews_v95/model/
#   data root: /opt/eews_v95/data/scalogram/
echo ""
echo "  Model checkpoint required: /opt/eews_v95/model/v95_pimes_champion.pth"
echo "  Dataset required: /opt/eews_v95/data/scalogram/scalogram_*.h5"
echo "  If present, run:"
echo "    ${VENV_DIR}/bin/python blind_test_2026.py --mode fit"
echo "    ${VENV_DIR}/bin/python blind_test_2026.py --mode eval"
echo ""

echo "═══════════════════════════════════════════════════════════"
echo " Setup complete."
echo "   App:       ${APP_DIR}"
echo "   Logs:      ${LOGS_DIR}"
echo "   Venv:      ${VENV_DIR}"
echo ""
echo " Re-run full audit:"
echo "   ${VENV_DIR}/bin/python ${APP_DIR}/scripts/blind_test_2026.py --mode fit"
echo "   ${VENV_DIR}/bin/python ${APP_DIR}/scripts/blind_test_2026.py --mode eval"
echo "═══════════════════════════════════════════════════════════"
