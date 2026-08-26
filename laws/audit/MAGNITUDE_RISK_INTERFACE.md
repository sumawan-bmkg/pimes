# MAGNITUDE RISK INTERFACE
## Architecture
Downstream probabilistic risk estimator. Executes only when LAWS warning level is `ELEVATED` or `RISK`.

## Inputs
- LAWS warning level (`ELEVATED`, `RISK`).
- ST-LAF regional activity score.
- Trailing activity duration.
- Historical network baseline statistics.

## Outputs
- Probabilities:
  - `P(M >= 5.0)`: float [0.0, 1.0]
  - `P(M >= 5.5)`: float [0.0, 1.0]
  - `P(M >= 6.0)`: float [0.0, 1.0]
- Quantile estimates (when validated):
  - `P10` / `P50` / `P90`
