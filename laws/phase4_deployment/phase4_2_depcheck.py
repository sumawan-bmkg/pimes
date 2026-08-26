#!/usr/bin/env python3
"""Check preprocessing deps in production venv."""
import importlib
for mod in ["pywt", "scipy", "torch", "numpy", "paramiko", "psycopg2"]:
    try:
        m = importlib.import_module(mod)
        ver = getattr(m, "__version__", "stdlib")
        print(f"OK {mod} {ver}")
    except ImportError as e:
        print(f"MISS {mod}: {e}")
