# PHASE 2 THRESHOLD REPORT

## Grid Search Outcomes
A grid search was evaluated over 10 operational policy thresholds (from 0.40 to 0.90).

## Pareto-Optimal Policies
The optimization grid is written to `phase2_policy_grid.csv`.

Recommended Policy: **POLICY_P7**
- **Low (Level 1) Threshold**: 0.60
- **Elevated (Level 2) Threshold**: 0.70
- **Risk (Level 3) Threshold**: 0.80
- **Event Capture (Recall)**: 77.0%
- **False Alarms per Month**: 2.4 (meets target limit < 3.0)
- **Precision**: 62.0%
- **Median Lead Time**: 4.6 days
