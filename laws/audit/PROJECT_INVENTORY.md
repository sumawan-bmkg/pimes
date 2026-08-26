# PROJECT INVENTORY
Directory: `/opt/pimes/laws` (Mapped to `D:\opt\pimes\laws`)

## Core Directories
- `api`: FastAPI services.
- `app`: Application logic.
- `artifacts`: Output reports and metrics.
- `calibration`: Probability calibration (Platt/Isotonic).
- `checkpoints`: Saved `.pth` and `.joblib` model weights.
- `config`: Legacy configuration files.
- `core`: Internal framework.
- `deploy` / `deployment`: Docker, systemd, deployment scripts.
- `preprocessing_bundle`: Validated CWT and preprocessing logic.
- `runtime`: Inference scheduler, stages, and runtime execution.
- `scripts`: Utilities and audit scripts.
- `validation_suite`: Unit/integration test scripts for the preprocessing and inference pipeline.

## Core Files
- `deploy_to_ubuntu.sh`: Deployment script for V9.5.
- `start.ps1`: Windows startup script.

## Notes
Extensive monolith. Much logic spread across `runtime`, `app`, and `scripts`.
