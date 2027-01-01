"""
test_legacy.py — test run_inference() with real ALR file.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(r'd:\opt\pimes\laws\runtime')))

from inference import run_inference

result = run_inference(
    checkpoint_path=r'd:\opt\pimes\laws\checkpoints\v95_pimes_champion.pth',
    year=2026,
    month=6,
    day=11,
    station_code='ALR',
    data_root=r'd:\opt\pimes\data\raw',
    kp_norm=0.0,
    dst_norm=0.0,
)
print('SUCCESS')
print('keys:', list(result.keys()))
pred = result.get('prediction', {})
for k, v in pred.items():
    print(f'  {k}: {v}')
