# API INVENTORY
Path: `/opt/pimes/laws/api` & `/opt/pimes/laws/shared_api`

## Framework
- FastAPI + Uvicorn

## Security
- API Key hardcoded in `runtime.yaml` (`PIMES_9f2Aq7LmX4nP8sV6Zr1KdY5HuT3BwEc`). Requires extraction to env vars.

## Existing Endpoints
- Basic prediction endpoints, likely real-time inference endpoints (`test_realtime_api.py`).
- Requires full restructuring to support:
  - `GET /health`
  - `GET /laws/current`
  - `GET /laws/history`
  - `GET /stlaf/current`
  - `GET /stlaf/history`
  - `GET /stations/status`
  - `GET /alerts/current`
