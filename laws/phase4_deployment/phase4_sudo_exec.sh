#!/usr/bin/env bash
# =================================================================
# PHASE 4.1 — SUDO EXECUTOR (prep + env perms + PostgreSQL migration)
# Run as root via:  sudo bash phase4_sudo_exec.sh
# =================================================================
set -euo pipefail

echo "=== PHASE 4.1 — SUDO EXECUTOR ==="

# 1. Deploy artifacts -> path yang diharapkan migration (/opt/pimes/laws/deploy/)
mkdir -p /opt/pimes/laws/deploy
cp -r /opt/pimes/laws/phase4_deployment/deploy/. /opt/pimes/laws/deploy/
echo "[OK] deploy artifacts -> /opt/pimes/laws/deploy"

# 2. Env file: root:laws 640 (group laws = daemon/migration reader; world 0)
chown root:laws /etc/pimes/phase4.env
chmod 640 /etc/pimes/phase4.env
echo "[OK] /etc/pimes/phase4.env -> root:laws 640"

# 3. Ownership: deployment+audit tree milik laws
chown -R laws:laws /opt/pimes/laws/deploy /opt/pimes/laws/phase4_deployment /opt/pimes/laws/audit
echo "[OK] ownership laws:laws on deploy/phase4_deployment/audit"

# 4. Env key names (NAMA SAJA, tanpa nilai)
echo "[INFO] env keys: $(cut -d= -f1 /etc/pimes/phase4.env | tr '\n' ' ')"

# 5. PostgreSQL migration AS laws (reads env file via group perms, no CLI secrets)
echo ""
echo "=== POSTGRESQL MIGRATION (as laws) ==="
sudo -u laws /opt/pimes/venv/bin/python3 \
    /opt/pimes/laws/phase4_deployment/deploy/phase4_1_01_postgresql_migration.py \
    --env-file /etc/pimes/phase4.env

echo ""
echo "=== SUDO EXECUTOR COMPLETE ==="
