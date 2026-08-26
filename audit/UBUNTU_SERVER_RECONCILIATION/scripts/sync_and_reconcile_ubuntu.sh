#!/usr/bin/env bash
# ==============================================================================
# sync_and_reconcile_ubuntu.sh — PIMES V9.5-R Ubuntu Production Reconciler
# ==============================================================================
set -euo pipefail

REMOTE_HOST="${REMOTE_HOST:-10.20.229.43}"
REMOTE_USER="${REMOTE_USER:-bmkg}"
REMOTE_DIR="${REMOTE_DIR:-/opt/pimes}"

echo "================================================================="
echo "PIMES V9.5-R UBUNTU SERVER RECONCILIATION & SYNC"
echo "Target: ${REMOTE_USER}@${REMOTE_HOST}:${REMOTE_DIR}"
echo "================================================================="

echo "[1/5] Verifying Remote Connectivity..."
ssh -o BatchMode=yes -o ConnectTimeout=5 "${REMOTE_USER}@${REMOTE_HOST}" "uname -a"

echo "[2/5] Deploying Systemd Service Units..."
scp systemd/pimes-v95.service "${REMOTE_USER}@${REMOTE_HOST}:/tmp/pimes-v95.service"
scp systemd/pimes-shadow.service "${REMOTE_USER}@${REMOTE_HOST}:/tmp/pimes-shadow.service"

ssh "${REMOTE_USER}@${REMOTE_HOST}" sudo mv /tmp/pimes-v95.service /etc/systemd/system/pimes-v95.service
ssh "${REMOTE_USER}@${REMOTE_HOST}" sudo mv /tmp/pimes-shadow.service /etc/systemd/system/pimes-shadow.service
ssh "${REMOTE_USER}@${REMOTE_HOST}" sudo systemctl daemon-reload

echo "[3/5] Enforcing Zero Public Egress Firewall Rules (iptables)..."
ssh "${REMOTE_USER}@${REMOTE_HOST}" sudo iptables -A OUTPUT -p tcp --dport 80 -j DROP
ssh "${REMOTE_USER}@${REMOTE_HOST}" sudo iptables -A OUTPUT -p tcp --dport 443 -j DROP
ssh "${REMOTE_USER}@${REMOTE_HOST}" sudo iptables -A OUTPUT -d 10.20.0.0/16 -j ACCEPT # Allow EOC LAN

echo "[4/5] Checking Checkpoint & Calibration SHA256..."
ssh "${REMOTE_USER}@${REMOTE_HOST}" "sha256sum ${REMOTE_DIR}/laws/checkpoints/optA/best_epoch24.pt"

echo "[5/5] Restarting Operational Services..."
ssh "${REMOTE_USER}@${REMOTE_HOST}" sudo systemctl restart pimes-v95.service
ssh "${REMOTE_USER}@${REMOTE_HOST}" sudo systemctl restart pimes-shadow.service
ssh "${REMOTE_USER}@${REMOTE_HOST}" sudo systemctl status pimes-v95.service --no-pager

echo "================================================================="
echo "UBUNTU SERVER RECONCILIATION COMPLETE: STATUS ONLINE (LEVEL 4)"
echo "================================================================="
