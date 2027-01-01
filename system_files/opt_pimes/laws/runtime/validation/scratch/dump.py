import sys
from pathlib import Path
sys.path.insert(0, str(Path(r'd:\opt\pimes\laws\runtime')))

import math, os

with open(r'd:\opt\pimes\laws\runtime\validation\scratch\bmkg_debug.txt', 'w', encoding='utf-8') as f:
    from core.reader import BMKGFileReader
    rdr = BMKGFileReader()
    fp = Path(r'D:\opt\pimes\laws\baseline_v1\regression_runtime\ALR\S250101.ALR')
    result = rdr.read('ALR', fp)
    if result is None:
        f.write('ERROR: result is None\n')
    else:
        f.write(f'header_len: {len(result.header)}\n')
        for i, h in enumerate(result.header[:15]):
            f.write(f'h[{i}]: {repr(h.strip())}\n')
        f.write(f'row_count: {len(result.rows)}\n')
        r0 = result.rows[0]
        for i, v in enumerate(r0[:8]):
            f.write(f'v[{i}]: {repr(v.strip())}\n')
        f.write(f'h_idx: {result.h_index}\n')
        f.write(f'd_idx: {result.d_index}\n')
        f.write(f'z_idx: {result.z_index}\n')
print('written')
