#!/usr/bin/env bash
# Phase 4.1 — remote prep steps (run via sudo -S)
set -euo pipefail

# 1. Deploy artifacts ke path yang diharapkan migration script (/opt/pimes/laws/deploy/)
mkdir -p /opt/pimes/laws/deploy
cp -r /opt/pimes/laws/phase4_deployment/deploy/. /opt/pimes/laws/deploy/
echo "DEPLOY_DIR_OK"

# 2. Ownership: deployment tree milik laws (daemon + migration sebagai laws)
chown -R laws:laws /opt/pimes/laws/deploy /opt/pimes/laws/phase4_deployment /opt/pimes/laws/audit
echo "CHOWN_OK"

# 3. Cek key env (NAMA SAJA, tanpa nilai secrets)
echo "ENV_KEYS:"
cut -d= -f1 /etc/pimes/phase4.env

echo "PREP_DONE"
