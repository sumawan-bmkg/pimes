# BASELINE REPORT
Baseline snapshot captured successfully.

## Snapshot Contents
- **Git Commit**: `git_commit.txt` (checked out branch main/dev)
- **File Integrity**: `file_manifest.sha256` generated for all repository files (excluding baseline binaries).
- **Environment**: Python packages exported to `pip_freeze.txt`.
- **Checkpoints**: SHA256 hashes generated for all model weights and calibration files under `/opt/pimes/laws/checkpoints`.
- **System Services**: Checked system status (inactive/docker/postgres missing locally on Windows host).

Validation gates must run in WSL Ubuntu environment during final deployment phase.
