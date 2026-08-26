#!/bin/bash
# PHASE 4.3 — T0 REPRESENTATION FORENSICS (READ-ONLY, NO MUTATION)
set -uo pipefail

echo "=== governance module source ==="
cat /opt/pimes/laws/phase4_deployment/phase4_2_3_qualification_clock.py 2>/dev/null | head -120

echo ""
echo "=== T0 mention in governance doc ==="
grep -niE "t0|scientific|clock_type|transition" /opt/pimes/laws/docs/PHASE4_2_3_QUALIFICATION_GOVERNANCE.md 2>/dev/null | head -40

echo ""
echo "=== T0 in migration/deploy scripts ==="
grep -rniE "t0_scientific|T0_SCIENTIFIC|clock_type.*SCIENTIFIC|scientific.*timestamp" /opt/pimes/laws/deploy/phase4_2_3_*.sql /opt/pimes/laws/deploy/phase4_2_3_*.py /opt/pimes/laws/deploy/phase4_2_3_*.sh 2>/dev/null | head -30

echo ""
echo "=== all files mentioning T0_SCIENTIFIC (production tree) ==="
grep -rln "T0_SCIENTIFIC" /opt/pimes/laws/audit/ /opt/pimes/laws/deploy/ /opt/pimes/laws/phase4_deployment/ /opt/pimes/laws/validation/ /opt/pimes/laws/docs/ 2>/dev/null | head -20

echo ""
echo "=== does any code WRITE clock_type=SCIENTIFIC? ==="
grep -rniE "UPDATE.*phase4_prospective_clock|clock_type.*=.*'SCIENTIFIC'|clock_type.*=.*SCIENTIFIC" /opt/pimes/laws/audit/ /opt/pimes/laws/deploy/ /opt/pimes/laws/phase4_deployment/ /opt/pimes/laws/validation/ 2>/dev/null | head -20
