from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ROOT))

from load_model import load_model

print("IMPORT OK")
print(load_model)
