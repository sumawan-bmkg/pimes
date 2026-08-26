#!/bin/bash
# PHASE 4.2 - SECURITY HARDENING (run as root via sudo)
set -eo pipefail
echo "=== PHASE 4.2 - SECURITY HARDENING ==="

# 1. Revoke CREATEDB (restore drill already PASS)
echo "[1] Revoking CREATEDB from laws..."
sudo -u postgres psql -c "ALTER ROLE laws NOCREATEDB;"
echo "CREATEDB_REVOKED"
sudo -u postgres psql -tAc "SELECT rolcreatedb FROM pg_roles WHERE rolname='laws';" | sed 's/^/[rolcreatedb] /'

# 2. Remove staging artifacts (b64 + temp scripts)
echo "[2] Removing staging artifacts..."
rm -f /tmp/runner.b64 /tmp/router.b64 /tmp/phase4_backup.b64 /tmp/phase4_restore.b64
rm -f /tmp/fix_line_endings.sh /tmp/fix_env_run_backup.sh /tmp/test_api_endpoints.sh /tmp/verify_db_records.sh
rm -f /tmp/pimes-phase4-shadow.service /tmp/phase4_backup.sh /tmp/phase4_restore.sh /tmp/phase4_backup.sh.b64
rm -f /opt/pimes/laws/runner.b64 /opt/pimes/laws/router.b64 2>/dev/null || true
echo "STAGING_CLEAN"
echo "--- residual b64 search:"
find /opt/pimes /tmp /home -name '*.b64' 2>/dev/null | head -5 || echo "none"

# 3. Env file permissions
echo "[3] Env file permissions:"
ls -la /etc/pimes/phase4.env /etc/pimes/

# 4. Credential leakage audit
echo "[4] Credential leakage audit..."
echo "--- bmkg bash_history hits (sudo pw):"
grep -c "precursor@admin2026" /home/bmkg/.bash_history 2>/dev/null || echo "0"
echo "--- root bash_history hits:"
grep -c "precursor@admin2026" /root/.bash_history 2>/dev/null || echo "0"
echo "--- journal hits (sudo pw):"
journalctl --no-pager -n 5000 2>/dev/null | grep -c "precursor@admin2026" || echo "0"
echo "--- journal hits (PGPASSWORD literal):"
journalctl --no-pager -n 5000 2>/dev/null | grep -ci "PGPASSWORD=" || echo "0"
echo "--- journal hits (otomatismon):"
journalctl --no-pager -n 5000 2>/dev/null | grep -c "otomatismon" || echo "0"
echo "--- env file CR check (should be empty):"
grep -c $'\r' /etc/pimes/phase4.env || echo "0"
echo "AUDIT_COMPLETE"
