#!/bin/bash
echo "STARTING INSTALL"
set -e
echo "apt update..."
echo "precursor@admin2026!" | sudo -S apt-get update -qq 2>&1 | tail -2
echo "installing python3-pip..."
echo "precursor@admin2026!" | sudo -S DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3-pip python3-venv 2>&1 | tail -3
echo "creating venv..."
echo "precursor@admin2026!" | sudo -S python3 -m venv /opt/pimes/laws/runtime/.venv
echo "precursor@admin2026!" | sudo -S chown -R bmkg:bmkg /opt/pimes/laws/runtime/.venv
echo "upgrading pip..."
/opt/pimes/laws/runtime/.venv/bin/pip install --upgrade pip -q 2>&1 | tail -2
echo "installing torch (CPU)..."
/opt/pimes/laws/runtime/.venv/bin/pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu 2>&1 | tail -3
echo "installing numpy scipy pandas..."
/opt/pimes/laws/runtime/.venv/bin/pip install numpy scipy pandas opencv-python-headless 2>&1 | tail -3
echo "installing psycopg2-binary..."
/opt/pimes/laws/runtime/.venv/bin/pip install psycopg2-binary 2>&1 | tail -3
echo "VERIFYING..."
/opt/pimes/laws/runtime/.venv/bin/python -c "import torch; import numpy; import scipy; import pandas; print('ALL OK: torch='+torch.__version__+' numpy='+numpy.__version__+' scipy='+scipy.__version__+' pandas='+pandas.__version__)"
echo "INSTALL DONE"
