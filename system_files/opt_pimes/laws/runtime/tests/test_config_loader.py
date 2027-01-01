from pathlib import Path
import sys
from pprint import pprint

ROOT = Path("/opt/pimes/laws/runtime")
sys.path.insert(0, str(ROOT))

from config_loader import load_config

print("=" * 70)
print("CONFIG LOADER TEST")
print("=" * 70)

cfg = load_config()

pprint(cfg)

print()
print("Config loader PASSED")
