#!/bin/bash
# PHASE 4.2 - BMKG CREDENTIAL FIX + SOURCE SCRUB
set -eo pipefail
echo "=== PHASE 4.2 - BMKG CREDS ==="

# 1. Update env file with real BMKG credentials
echo "[1] Updating env file BMKG creds..."
sudo sed -i 's/^BMKG_USER=CHANGE_ME$/BMKG_USER=precursor/' /etc/pimes/phase4.env
sudo sed -i 's/^BMKG_PASSWORD=CHANGE_ME$/BMKG_PASSWORD=otomatismon/' /etc/pimes/phase4.env
echo "ENV_UPDATED"
sudo grep -c '^BMKG_USER=precursor$' /etc/pimes/phase4.env
sudo grep -c '^BMKG_PASSWORD=otomatismon$' /etc/pimes/phase4.env

# 2. Scrub hardcoded password from geomagnetic_fetcher.py
echo "[2] Scrubbing hardcoded creds from geomagnetic_fetcher.py..."
FETCHER=/opt/pimes/laws/preprocessing_bundle/data_fetching/geomagnetic_fetcher.py
cp "$FETCHER" "$FETCHER.bak"
/opt/pimes/venv/bin/python3 - <<'PYEOF'
import re
from pathlib import Path
p = Path("/opt/pimes/laws/preprocessing_bundle/data_fetching/geomagnetic_fetcher.py")
src = p.read_text(encoding="utf-8")

# Replace SSH_CONFIG block with env-driven config
new_config = """SSH_CONFIG = {
    'host': os.environ.get('BMKG_HOST', '202.90.198.224'),
    'port': int(os.environ.get('BMKG_PORT', '4343')),
    'username': os.environ.get('BMKG_USER', 'precursor'),
    'password': os.environ.get('BMKG_PASSWORD', ''),
}"""
pattern = re.compile(r"SSH_CONFIG = \{[^}]*\}", re.DOTALL)
if pattern.search(src):
    src = pattern.sub(new_config, src)
    p.write_text(src, encoding="utf-8")
    print("SSH_CONFIG_SCRUBBED")
else:
    print("SSH_CONFIG_PATTERN_NOT_FOUND - manual review needed")
    raise SystemExit(1)
PYEOF

# 3. Verify no plaintext password remains in source
echo "[3] Verifying scrub..."
if grep -q "otomatismon" /opt/pimes/laws/preprocessing_bundle/data_fetching/geomagnetic_fetcher.py; then
    echo "SCRUB_FAIL: password still in source"
    cp "$FETCHER.bak" "$FETCHER"
    exit 1
fi
echo "SCRUB_OK: no plaintext creds in source"

# 4. Verify fetcher still imports + env injection works
echo "[4] Verifying fetcher loads with env injection..."
BMKG_PASSWORD=otomatismon /opt/pimes/venv/bin/python3 -c "
import sys
sys.path.insert(0, '/opt/pimes/laws/preprocessing_bundle/data_fetching')
from geomagnetic_fetcher import SSH_CONFIG
assert SSH_CONFIG['password'] == 'otomatismon', 'env injection failed'
assert SSH_CONFIG['username'] == 'precursor'
assert SSH_CONFIG['host'] == '202.90.198.224'
print('ENV_INJECTION_OK', SSH_CONFIG['host'], SSH_CONFIG['port'])
"
rm -f "$FETCHER.bak"
echo "=== DONE ==="
