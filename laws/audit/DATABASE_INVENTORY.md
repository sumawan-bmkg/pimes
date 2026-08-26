# DATABASE INVENTORY
Target: PostgreSQL

## Configuration
- DB Host: `localhost`
- DB Port: 5432
- DB Name: `pimes`
- DB User: `pimesuser`
- DB Pass: `Precursor@2026!`

## Existing Legacy Tables
Written by `runtime/db_writer.py`:
- `runtime_batches`: `run_time`, `model`, `total`, `success`, `missing`, `failed`
- `runtime_predictions`: `batch_id`, `station`, `status`, `detection_prob`, `detection_class`, `azimuth_deg`, `gate_value`, `prediction`, `error`

## Findings
Missing explicit LAWS alert tables, ST-LAF spatio-temporal tables, and robust system health tracking. Schema requires upgrade to support 4-level LAWS and ST-LAF.
