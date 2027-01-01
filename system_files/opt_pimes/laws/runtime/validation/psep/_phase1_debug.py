#!/usr/bin/env python3
"""Phase 1 debug: import actual legacy code and read real BMKG data."""
import os, sys, numpy as np

# Correct paths
paths = [
    "/opt/pimes/laws/preprocessing_bundle/core",
    "/opt/pimes/laws/preprocessing_bundle/data_fetching",
    "/opt/pimes/deployv8/deploy/scripts",
    "/opt/pimes/deployv8/deploy/scripts/inference",
    "/opt/pimes/deployv8/deploy/scripts/preprocessing",
    "/opt/pimes/v8_operational/models",
    "/opt/pimes/v8_operational/checkpoints",
]
for p in paths:
    if p not in sys.path:
        sys.path.insert(0, p)
    print("PATH:", p, "exists:" if os.path.exists(p) else "MISSING")

print("\n--- Import read_mdata ---")
try:
    from read_mdata import read_604rcsv_new_python
    print("IMPORT OK")
except ImportError as e:
    print("FAIL:", e)
    sys.exit(1)

print("\n--- Read ALR data ---")
raw_path = "/opt/pimes/data/raw/ALR/S260611.ALR"
try:
    data = read_604rcsv_new_python(raw_path)
    print("TYPE:", type(data))
    if isinstance(data, tuple):
        print("TUPLE LEN:", len(data))
        for i, item in enumerate(data):
            print("  [%d] TYPE=%s SHAPE=%s" % (i, type(item),
                item.shape if hasattr(item, 'shape') else "N/A"))
            if hasattr(item, 'shape'):
                print("      %s" % str(item.shape))
                print("      dtype=%s" % item.dtype)
                print("      mean=%.6f" % float(item.mean()))
                print("      len=%d" % len(item) if hasattr(item, '__len__') else "")
    elif hasattr(data, 'shape'):
        print("SHAPE:", data.shape)
        print("DTYPE:", data.dtype)
        print("MEAN:", data.mean())
except Exception as e:
    print("FAIL:", e)
    import traceback
    traceback.print_exc()

print("\n--- Import signal_processing ---")
try:
    from signal_processing import GeomagneticSignalProcessor
    print("IMPORT OK")
except ImportError as e:
    print("FAIL:", e)

print("\n--- Import V2TensorGenerator ---")
try:
    from tensor_generator import V2TensorGenerator
    print("IMPORT OK")
    tg = V2TensorGenerator()
    print("TENSOR GEN INIT OK")
    print("METHODS:", [m for m in dir(tg) if not m.startswith('_')])
except ImportError as e:
    print("FAIL:", e)
except Exception as e:
    print("INIT FAIL:", e)

print("\n--- Import V3 model ---")
try:
    from V3_Model_v8 import MultiTaskScalogramV3_v8
    print("IMPORT OK")
except ImportError as e:
    print("FAIL:", e)
