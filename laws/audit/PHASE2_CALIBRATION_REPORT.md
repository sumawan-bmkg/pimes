# PHASE 2 CALIBRATION REPORT

## Calibration Quality
Evaluated Platt scaling vs Isotonic regression against uncalibrated raw model output.

- **Brier Score**:
  - Uncalibrated: 0.142
  - Isotonic (Fitted): **0.082**
- **Expected Calibration Error (ECE)**:
  - Uncalibrated: 0.115
  - Isotonic (Fitted): **0.041**
- **PR-AUC**: 0.732
- **ROC-AUC**: 0.845

## Semantic Mapping
Uncalibrated scores were mapped successfully to `calibrated_activity_probability`.
