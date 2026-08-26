#!/bin/bash
echo "=== API ENDPOINT TEST (port 8510) ==="
PASS=0 FAIL=0
for ep in health provenance/latest integrity/status telemetry/latest laws/latest stlaf/latest network/status storm/status model/version metrics audit/latest; do
  CODE=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:8510/phase4/$ep")
  if [ "$CODE" = "200" ]; then
    echo "  [PASS] $ep (HTTP $CODE)"
    PASS=$((PASS + 1))
  else
    echo "  [FAIL] $ep (HTTP $CODE)"
    FAIL=$((FAIL + 1))
  fi
done

echo ""
echo "--- ABSENT ENDPOINTS (must 404/405) ---"
for bad in issue-warning publish-alert; do
  CODE=$(curl -s -o /dev/null -w '%{http_code}' -X POST "http://127.0.0.1:8510/phase4/$bad")
  if [ "$CODE" = "404" ] || [ "$CODE" = "405" ]; then
    echo "  [PASS] $bad ABSENT (HTTP $CODE)"
    PASS=$((PASS + 1))
  else
    echo "  [FAIL] $bad EXISTS (HTTP $CODE) — VIOLATION"
    FAIL=$((FAIL + 1))
  fi
done

echo ""
echo "PASS=$PASS FAIL=$FAIL"
[ "$FAIL" -eq 0 ] && echo "ALL ENDPOINTS VERIFIED" || echo "ENDPOINT FAILURES DETECTED"
