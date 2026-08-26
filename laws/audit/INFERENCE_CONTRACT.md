# INFERENCE CONTRACT
## Flow
Raw Input (H/D/Z) → PC3 Filter → CWT (cmor1.5-1.0) → Tensor Generation → V9.5 Checkpoint → Probability Output

## Schemas
- **Raw Input:** Time-series arrays `raw_h`, `raw_d`, `raw_z` of shape `(1440,)` (representing 24 hours at 1-min pooling).
- **Feature Tensor:** Output tensor of shape `(3, 128, 1440)` representing components, scales, and time.
- **Cosmic Features:** `(2,)` representing `Kp_norm` and `Dst_norm`.
- **Model Output:**
  - `detection_prob`: Float probability of event.
  - `detection_class`: Binary decision (0 or 1).
  - `azimuth_deg`: Float degrees `[0, 360)`.
  - `gate_value`: Float scalar.
- **Postprocessing:** `runtime/prediction_metadata.py` annotates inference times, versions, and cosmic gates into the final schema payload.
