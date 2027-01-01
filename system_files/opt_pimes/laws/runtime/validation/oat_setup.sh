#!/bin/bash
set -e
echo "=== STEP 1: Symlink intial -> initial ==="
ln -sf /mnt/d/opt/pimes/initial /opt/pimes/intial 2>/dev/null || echo "symlink exists or created"
ls -la /opt/pimes/intial/read_mdata.py

echo "=== STEP 2: Test import read_604rcsv_new_python ==="
python3 << 'PYEOF'
import sys
sys.path.insert(0, "/opt/pimes/intial")
from read_mdata import read_604rcsv_new_python
print("IMPORT OK:", read_604rcsv_new_python)
PYEOF

echo "=== STEP 3: Check Python, Torch, Paths ==="
python3 --version
python3 -c "import torch; print('torch', torch.__version__)"
python3 -c "import sys; print('PWD:', __import__('os').getcwd())"
ls -la /mnt/d/opt/pimes/data/raw/ALR/ 2>/dev/null
ls -la /mnt/d/opt/pimes/laws/checkpoints/v95_pimes_champion.pth 2>/dev/null | head -3
wc -c /opt/pimes/intial/read_mdata.py 2>/dev/null
