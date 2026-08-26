# ARCHITECTURE FREEZE
## 1. Frozen Components
- Model weights (`v95_pimes_champion.pth`, `v95_pimes_optA.pth`, `v8_supcon_best.pth`).
- CWT preprocessing mathematics (`cmor1.5-1.0` scale definitions).

## 2. Reusable Components
- Preprocessing code blocks (`ulf2_feature_extractor.py`).
- Inference pipeline scheduler framework.

## 3. Components Requiring Modification
- Path handling (removal of hardcoded `/opt/pimes` and Windows absolute paths in source).
- Database interface (transition to additive schema mapping).

## 4. Components Requiring Creation
- `warning_policy.py`: Decoupled 4-level state engine.
- `stlaf_engine.py`: Node status spatial/temporal coherence tracker.
- `storm_gate.py`: Exogenous Kp/Dst gating logic.
- `historical_replay.py`: Strictly chronological replay validation execution pipeline.

## 5. Prohibited Modifications
- Direct training or fine-tuning of neural net weights.
- Destruction of baseline databases or historical alert records.
- Epstein/zero clipping mathematics modifications.

## 6. Unresolved Risks
- WSL Python package setup. Windows-based host execution works, but remote staging VM needs correct target dependencies.

## 7. Implementation Order
1. Phase 1: Establish Scientific Contracts and Policy specs.
2. Phase 2: Ingestion & Quality verification.
3. Phase 3: Preprocessing audit.
4. Phase 4-7: Warning engine creation (Policy, Storm, Spatial, Temporal).
5. Phase 8: ST-LAF.
6. Phase 11: Replay Engine validation.
7. Phase 12-13: MLOps & Staging.
