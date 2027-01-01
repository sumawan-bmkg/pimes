#!/usr/bin/env python3
"""Debug: try to import and run legacy reader."""
import os, sys

# Add all possible paths
paths = [
    "/opt/pimes/initial",
    "/opt/pimes/deployv8/deploy/scripts",
    "/opt/pimes/deployv8/deploy/scripts/inference",
    "/opt/pimes/deployv8/deploy/scripts/preprocessing",
    "/opt/pimes/deployv8/deploy/scripts/models",
    "/opt/pimes/v8_operational/models",
]
for p in paths:
    if p not in sys.path:
        sys.path.insert(0, p)
    print("PATH:", p, "exists:" if os.path.exists(p) else "MISSING")

# Try to import reader
print("\n--- Trying read_mdata ---")
try:
    from read_mdata import read_604rcsv_new_python
    print("IMPORT OK")
except ImportError as e:
    print("IMPORT FAIL:", e)
    # Find where read_mdata might be
    import subprocess
    r = subprocess.run(["find", "/opt/pimes", "-name", "read_mdata*.py", "-type", "f"],
                      capture_output=True, text=True)
    print("FIND:", r.stdout[:500])
    
    # Try python directly
    r = subprocess.run(["ls", "-la", "/opt/pimes/initial/"], capture_output=True, text=True)
    print("INITIAL DIR:", r.stdout[:500])

# Try
print("\n--- Reading test file ---")
test = "/opt/pimes/data/raw/ALR/S260611.ALR"
if os.path.exists(test):
    print("FILE EXISTS:", test)
    with open(test) as f:
        print("FIRST 5 LINES:")
        for i, line in enumerate(f):
            if i < 5:
                print(repr(line))
else:
    print("FILE MISSING:", test)
    # Search for any ALR data file
    r = subprocess.run(["find", "/opt/pimes/data", "-name", "*ALR*", "-type", "f"],
                      capture_output=True, text=True)
    print("ALR FILES:", r.stdout[:500])
