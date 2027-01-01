from pathlib import Path

PROJECT_ROOT = Path("/opt/pimes")

LAWS_ROOT = PROJECT_ROOT / "laws"

PREPROCESSING_ROOT = LAWS_ROOT / "preprocessing_bundle"

INITIAL_ROOT = PROJECT_ROOT / "intial"

CHECKPOINT_ROOT = LAWS_ROOT / "checkpoints"

DEFAULT_DATA_ROOT = (
    LAWS_ROOT /
    "baseline_v1" /
    "regression_runtime"
)
