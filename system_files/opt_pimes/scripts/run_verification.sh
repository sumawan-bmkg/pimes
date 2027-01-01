#!/usr/bin/env bash
set -euo pipefail

REPORT_FILE="/opt/pimes/fix_all_report.md"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S %Z')

# Initialise report
echo "# PIMES Verification Report" > "$REPORT_FILE"
echo "Generated at: $TIMESTAMP" >> "$REPORT_FILE"

echo "" >> "$REPORT_FILE"

# 1. Service status
SERVICE_STATUS=$(systemctl is-active pimes-web.service)
echo "## Service Status" >> "$REPORT_FILE"
echo "pimes-web.service: $SERVICE_STATUS" >> "$REPORT_FILE"

echo "" >> "$REPORT_FILE"

# 2. HTTP endpoint checks
ENDPOINTS=(
  "http://127.0.0.1:8080/api/health"
  "http://127.0.0.1:8080/api/formal-candidate-stats"
  "http://127.0.0.1:8080/watch-intelligence"
  "https://pimes.online/watch-intelligence"
)

echo "## HTTP Endpoint Checks" >> "$REPORT_FILE"
for url in "${ENDPOINTS[@]}"; do
  CODE=$(curl -s -o /dev/null -w "%{http_code}" "$url" || echo "ERR")
  echo "- $url → $CODE" >> "$REPORT_FILE"
done

echo "" >> "$REPORT_FILE"

# 3. Database view row count
VIEW_COUNT=$(psql -U bmkg -d pocc -t -c "SELECT COUNT(*) FROM public.v_formal_warning_candidates;" | tr -d '[:space:]')
echo "## View Row Count" >> "$REPORT_FILE"
echo "public.v_formal_warning_candidates rows: $VIEW_COUNT" >> "$REPORT_FILE"

echo "" >> "$REPORT_FILE"

# Helper to query recent rows safely (order by primary key or date)
query_recent() {
  local table=$1
  local order_col=$2
  echo "--- $table (latest 3 rows) ---"
  psql -U bmkg -d pocc -c "SELECT * FROM public.$table ORDER BY $order_col DESC LIMIT 3;"
}

# 4. Recent rows from key tables
echo "## Recent daily_reports" >> "$REPORT_FILE"
query_recent daily_reports report_date >> "$REPORT_FILE"

echo "## Recent daily_station_results" >> "$REPORT_FILE"
query_recent daily_station_results id >> "$REPORT_FILE"

echo "## Recent pimes_telegram_notification_state" >> "$REPORT_FILE"
query_recent pimes_telegram_notification_state updated_at >> "$REPORT_FILE"

echo "" >> "$REPORT_FILE"

# 5. Summary
echo "## Summary" >> "$REPORT_FILE"
echo "All checks completed. Service status: $SERVICE_STATUS. View rows: $VIEW_COUNT." >> "$REPORT_FILE"
