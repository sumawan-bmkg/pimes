#!/usr/bin/env bash
# =================================================================
# PHASE 4.1 — UBUNTU SUDO BOOTSTRAP (run once, as sudo)
# =================================================================
# Creates: laws service account, PostgreSQL role+DB, env file, perms.
# Run:  sudo bash bootstrap_sudo.sh
# =================================================================
set -euo pipefail

echo "=== PHASE 4.1 — SUDO BOOTSTRAP ==="

# ── 1. laws service account ──────────────────────────────────────
if id laws >/dev/null 2>&1; then
    echo "[SKIP] laws account exists"
else
    useradd --system --home /opt/pimes --shell /usr/sbin/nologin laws
    echo "[OK] laws account created"
fi

# ── 2. PostgreSQL role + database ─────────────────────────────────
if sudo -u postgres psql -tAc "SELECT 1 FROM pg_roles WHERE rolname='laws'" | grep -q 1; then
    echo "[SKIP] laws PG role exists"
else
    sudo -u postgres psql -c "CREATE ROLE laws LOGIN;"
    echo "[OK] laws PG role created"
fi

if sudo -u postgres psql -tAc "SELECT 1 FROM pg_database WHERE datname='phase4_telemetry'" | grep -q 1; then
    echo "[SKIP] phase4_telemetry DB exists"
else
    sudo -u postgres psql -c "CREATE DATABASE phase4_telemetry OWNER laws;"
    echo "[OK] phase4_telemetry DB created (owner=laws)"
fi

# ── 3. env file ───────────────────────────────────────────────────
if [[ ! -f /etc/pimes/phase4.env ]]; then
    mkdir -p /etc/pimes
    if [[ -f /opt/pimes/laws/phase4_deployment/deploy/env/phase4.env.template ]]; then
        cp /opt/pimes/laws/phase4_deployment/deploy/env/phase4.env.template /etc/pimes/phase4.env
        # Generate strong password if placeholder remains
        if grep -q "CHANGE_ME_STRONG_PASSWORD" /etc/pimes/phase4.env; then
            GEN="$(openssl rand -hex 32)"
            sed -i "s/CHANGE_ME_STRONG_PASSWORD/$GEN/" /etc/pimes/phase4.env
            sudo -u postgres psql -c "ALTER ROLE laws PASSWORD '$GEN';"
            echo "[OK] PGPASSWORD generated + set on laws role"
        fi
    else
        echo "[WARN] env template missing — create /etc/pimes/phase4.env manually"
    fi
    chown root:laws /etc/pimes/phase4.env
    chmod 600 /etc/pimes/phase4.env
    echo "[OK] /etc/pimes/phase4.env created (chmod 600)"
else
    echo "[SKIP] /etc/pimes/phase4.env exists"
fi

# ── 4. Verify ─────────────────────────────────────────────────────
echo ""
echo "=== VERIFY ==="
sudo -u postgres psql -tAc "SELECT 'db:', current_database(), 'role:', rolname FROM pg_roles WHERE rolname='laws';"
sudo -u postgres psql -d phase4_telemetry -c "SELECT current_database(), current_user;"
ls -la /etc/pimes/phase4.env
id laws
echo ""
echo "=== BOOTSTRAP COMPLETE ==="
echo "Next: bmkg user runs deploy.sh (non-sudo parts) as laws where needed."
