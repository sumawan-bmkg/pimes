# SERVICE INVENTORY

## Monolithic Services
- `deploy_to_ubuntu.sh` targets a systemd service `eews-v95.service` on Ubuntu.
- No local running services found (no postgres, no nginx, no prometheus) in active state on host.

## Scheduler
- Implemented in Python (`runtime/scheduler.py`). Configured to run every 3600 seconds.

## Missing Services
- MLFlow tracking.
- Prometheus/Grafana (metrics).
- Docker Compose setup is minimal or non-existent in current host execution path.
