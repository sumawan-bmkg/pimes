# DATABASE MIGRATION PLAN
## Existing Schema
- `runtime_batches`:
  - `id` (PK)
  - `run_time`, `model`, `total`, `success`, `missing`, `failed`
- `runtime_predictions`:
  - `id` (PK, implied)
  - `batch_id` (FK)
  - `station`
  - `status`
  - `detection_prob`, `detection_class`
  - `azimuth_deg`, `azimuth_sin`, `azimuth_cos`
  - `gate_value`
  - `prediction` (JSON)
  - `error`

## Migration Plan (Additive)
- **NO DESTRUCTIVE ACTIONS**: Do not drop tables. Do not delete historical records.
- **Table: `laws_alerts`**
  - Add for 4-level alerts (`QUIET`, `LOW`, `ELEVATED`, `RISK`).
  - Columns: `alert_id`, `timestamp`, `state`, `level`, `activity_score`, `calibrated_probability`, `persistence_hours`, `station_consensus`, `spatial_coherence`, `storm_status`, `data_quality`, `evidence_window`.
- **Table: `stlaf_fields`**
  - Add to store ST-LAF spatial snapshots.
  - Columns: `timestamp`, `field_state`, `regional_activity`, `spatial_coherence`, `temporal_persistence`, `evolution`, `stations_json`, `hotspots_json`.
- **Table: `system_health`**
  - Metrics and station status logging.
- **Table: `model_registry`**
  - Track deployed model version constraints.
