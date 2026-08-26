# REUSE PLAN
## Reuse As-Is
- Preprocessing engine (`ulf2_feature_extractor.py`) to maintain alignment with frozen model weights.
- Frozen model checkpoints (`v95_pimes_champion.pth`, `v95_pimes_optA.pth`).
- Calibration scripts (fit logic) to calibrate probability.

## Modify / Refactor
- `runtime/inference.py`: Make paths cross-platform compatible and decouple validation steps.
- `api`: Rebuild endpoints to expose current/historical LAWS, alerts, ST-LAF snapshots, and system health status.
- `database`: Extend schema to store 4-level states, consensus metrics, and ST-LAF data.

## Create New
- `runtime/warning_policy.py`: Decision module separating model probability from final states.
- `runtime/stlaf_engine.py`: Node graph computation, spatial consensus, and temporal expansion tracking.
- `runtime/storm_gate.py`: Storm gating utilizing real Kp/Dst.
- `replay/historical_replay.py`: Pure chronological evaluation engine.
