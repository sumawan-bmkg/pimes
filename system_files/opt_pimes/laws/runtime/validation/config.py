"""
Validation config — paths, thresholds, constants.
"""
from pathlib import Path

# Paths
RUNTIME_ROOT = Path(__file__).resolve().parent.parent

PROJECT_ROOT = RUNTIME_ROOT.parent

LEGACY_INFERENCE = RUNTIME_ROOT / "inference.py"
NEW_SCHEDULER = RUNTIME_ROOT / "scheduler.py"
CHECKPOINT = Path("/opt/pimes/laws/checkpoints/v95_pimes_champion.pth")
OUTPUT = RUNTIME_ROOT / "runtime_archive"
GOLDEN_DIR = RUNTIME_ROOT / "validation" / "golden_dataset"
REPORT_DIR = RUNTIME_ROOT / "validation" / "reports"
FIGURE_DIR = RUNTIME_ROOT / "validation" / "figures"
COMPARISON_DIR = RUNTIME_ROOT / "validation" / "comparisons"

# Tolerance
TOL_PROB = 1e-6
TOL_MAG = 1e-6
TOL_AZ_DEG = 0.01
TOL_TENSOR = 1e-6

# Paths for production modules
PREPROC_BUNDLE = PROJECT_ROOT / "preprocessing_bundle"
PREPROC_CORE = PREPROC_BUNDLE / "core"
PREPROC_TG = PREPROC_BUNDLE / "tensor_generation"
