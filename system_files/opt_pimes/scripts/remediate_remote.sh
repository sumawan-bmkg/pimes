#!/usr/bin/env bash
set -e

ts=$(date +%Y%m%d_%H%M%S)
backup=/tmp/pimes_sync_${ts}
mkdir -p "$backup"
cp -a /opt/pimes/config/m0_gate.py "$backup/"
cp -a /opt/pimes/scripts/create_candidate_view.sql "$backup/"
cp -a /opt/pimes/scripts/fill_missing_evidence.py "$backup/"
cp -a /opt/pimes/remote_web_app.py "$backup/"
cp -a /opt/pimes/web/templates/watch_intelligence.html "$backup/"
cp -a /opt/pimes/tests/test_formal_gate.py "$backup/"

pgpass=$(mktemp)
echo "localhost:5432:pocc:bmkg:precursor@admin2026!" > "$pgpass"
chmod 600 "$pgpass"
export PGPASSFILE="$pgpass"

psql -h localhost -U bmkg -d pocc -f /opt/pimes/scripts/create_candidate_view.sql

PYTHONPATH=/opt/pimes python /opt/pimes/scripts/fill_missing_evidence.py --start 2026-01-01 --end 2026-05-31

python -m py_compile /opt/pimes/config/m0_gate.py /opt/pimes/scripts/fill_missing_evidence.py /opt/pimes/remote_web_app.py /opt/pimes/tests/test_formal_gate.py

cd /opt/pimes && pytest -q > test_results.txt

if sudo -n systemctl restart pimes-web.service; then
  restart_status="restarted"
else
  restart_status="manual required"
fi

health=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8080/api/health)
stats=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8080/api/formal-candidate-stats)
watch_local=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8080/watch-intelligence)
watch_pub=$(curl -k -s -o /dev/null -w "%{http_code}" https://pimes.online/watch-intelligence)

cat > /opt/pimes/fix_all_report.md <<'REPORT'
# PIMES remediation report $(date)

- Backup directory: $backup
- View applied
- Evidence filled
- Pytest exit code: $?
- Service restart: $restart_status
- HTTP health: $health
- Stats endpoint: $stats
- Watch (local): $watch_local
- Watch (public): $watch_pub
REPORT

rm -f "$pgpass"
echo "---DONE---"
