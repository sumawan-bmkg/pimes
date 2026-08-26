# CONFIGURATION TOPOLOGY
## Legacy Configuration
- `/opt/pimes/config/config.yaml`: Used by data pipelines and processing scripts.
  - Contains absolute paths, DB host/credentials. (Infrastructure config).
  - Loaded at startup.
- `/opt/pimes/config/db.yaml`: DB credentials only.
- `/opt/pimes/config/system.yaml`: System configuration.
- `/opt/pimes/config/stations.csv`: Station metadata registry.
- `/opt/pimes/laws/runtime/config/runtime.yaml`: Used by `runtime/service_config.py`.
  - Defines DB connections, ML threshold `probability_threshold`, and `api_key`.
  - Loaded at startup by Inference / Predictor.
  - Contains API credentials and thresholds.

## Future Proposed Layer
`/opt/pimes/laws/config/`
- `laws_policy.yaml`: All LAWS state thresholds and hysteresis parameters.
- `stlaf.yaml`: Spatial/temporal graph configuration.
- `storm_gate.yaml`: Kp/Dst storm conditions.
- `runtime.yaml`: Service endpoints, DB connections (keys in env).
- `stations.yaml`: Station metadata.
