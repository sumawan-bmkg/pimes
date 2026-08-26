#!/bin/bash
# PHASE 4.2 - Server staging cleanup + daemon final verify
set -eo pipefail

echo "=== CLEANUP STAGING ==="
rm -f /tmp/*.b64 /tmp/phase4_2_* /tmp/verify_live* /tmp/unit.b64 /tmp/phase4_live* 2>/dev/null || true
echo "removed"

echo ""
echo "=== REMAINING B64 ==="
ls /tmp/*.b64 2>/dev/null || echo "NONE"

echo ""
echo "=== DAEMON STATUS ==="
systemctl is-active pimes-phase4-shadow.service

echo ""
echo "=== DAEMON LOG (tail) ==="
journalctl -u pimes-phase4-shadow.service -n 15 --no-pager -o cat | tail -15
