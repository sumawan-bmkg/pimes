"""Inspect reader output structure."""
import sys, os, json, numpy as np
sys.path = [os.path.dirname(__file__)] + sys.path
sys.path += ["/opt/pimes/laws/preprocessing_bundle/core",
             "/opt/pimes/laws/preprocessing_bundle/data_fetching",
             "/opt/pimes/deployv8/deploy/scripts",
             "/opt/pimes/deployv8/deploy/scripts/preprocessing"]

for k in list(sys.modules.keys()):
    if 'legacy_wiring' in k:
        del sys.modules[k]

from read_mdata import read_604rcsv_new_python

data = read_604rcsv_new_python(2026, 6, 11, "alr", "/opt/pimes/data/raw/")
print("TYPE:", type(data))
print("LEN:", len(data) if hasattr(data, '__len__') else "N/A")
if isinstance(data, tuple):
    for i, v in enumerate(data):
        print("[%d] TYPE=%s" % (i, type(v)))
        if hasattr(v, 'shape'):
            print("    shape=%s dtype=%s" % (v.shape, v.dtype))
            print("    min=%.4f max=%.4f" % (float(v.min()), float(v.max())))
        elif hasattr(v, 'keys'):
            print("    keys=%s" % list(v.keys()))
elif hasattr(data, 'shape'):
    print("SHAPE:", data.shape, "DTYPE:", data.dtype)
    print("VALUES:", data.flatten()[:20])
