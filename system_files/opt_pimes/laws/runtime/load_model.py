from pathlib import Path
import sys

ROOT = Path("/opt/pimes")

sys.path.insert(0, str(ROOT / "laws"))

from app.models.v95_model import V95PimesInference


def load_model(
    checkpoint_path,
    device="cpu",
):
    model = V95PimesInference(
        checkpoint_path=checkpoint_path,
        device=device,
    )
    return model
