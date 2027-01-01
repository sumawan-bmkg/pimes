from pathlib import Path

import yaml


CONFIG_PATH = (
    Path(__file__).parent
    / "config"
    / "runtime.yaml"
)


def load_config(config_path=None):
    """
    Load runtime configuration from YAML.
    """

    path = Path(config_path) if config_path else CONFIG_PATH

    if not path.exists():
        raise FileNotFoundError(
            f"Configuration file not found: {path}"
        )

    with path.open(
        "r",
        encoding="utf-8",
    ) as f:

        config = yaml.safe_load(f)

    return config


if __name__ == "__main__":

    from pprint import pprint

    pprint(load_config())

