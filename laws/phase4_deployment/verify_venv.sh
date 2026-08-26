#!/usr/bin/env bash
# Verify Phase 4.1 venv deps on Ubuntu
set -euo pipefail
source /opt/pimes/venv/bin/activate
echo "python: $(python3 --version)"
python3 -c "import torch; print('torch OK:', torch.__version__)"
python3 -c "import psycopg2; print('psycopg2 OK:', psycopg2.__version__)"
python3 -c "import numpy; print('numpy OK:', numpy.__version__)"
python3 -c "import fastapi; print('fastapi OK:', fastapi.__version__)"
python3 -c "import lightgbm; print('lightgbm OK:', lightgbm.__version__)"
python3 -c "import pywt; print('PyWavelets OK:', pywt.__version__)"
python3 -c "import h5py; print('h5py OK:', h5py.__version__)"
python3 -c "import scipy; print('scipy OK:', scipy.__version__)"
echo "VENV_VERIFY_DONE"
