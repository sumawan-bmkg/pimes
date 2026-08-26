# MODEL FREEZE CONTRACT
## Checkpoint Integrity
All models are frozen and immutable. No retraining or fine-tuning is permitted.

### 1. v95_pimes_champion.pth
- **SHA256:** `1B114CE6CB7E4DF111CF0C6BF38274137294B61C8E0DFFAB4F79950D68251A00`
- **Size:** 38,937,867 bytes
- **Architecture:** `MultiTaskScalogramV9_5_Bayesian` (EfficientNet-B1 + BiGRU + GNN + BayesianAzimuthHead)
- **Input Shape:**
  - `x_img`: `(1, 3, 128, 1440)`
  - `x_cosmic`: `(1, 2)` (Kp_norm, Dst_norm)
  - `prior_vec`: `(1, 360)`
  - `station_id`: `(1,)`
- **Preprocessing:** CWT with `cmor1.5-1.0` (128 scales).
- **Normalization:** `[H, Z, log10(Z/H)]` + Instance normalization.
- **Output Schema:** `{detection_prob: float, detection_class: int, azimuth_deg: float, azimuth_sin: float, azimuth_cos: float, gate_value: float}`
- **Required Modules:** `app.models.v95_model`, `Bayesian.V9_5_Bayesian_Model`.
- **External Artifacts:** `priors/` directory (Station prior probabilities).
- **Verification:** Loadable via `V95PimesInference` without modifications.

### 2. v95_pimes_optA.pth
- **SHA256:** `44D96367B36B2AF835EB85041991269EA2A09145B83E0AE4C1531D56B580A938`
- **Size:** 43,434,894 bytes
- **Architecture:** `MultiTaskScalogramV9_5_Bayesian`
- **Input Shape:** Same as champion.
- **Preprocessing & Normalization:** Same as champion.
- **Output Schema:** Same as champion.
- **Required Modules:** Same as champion.
- **External Artifacts:** Same as champion.
- **Verification:** Loadable via `V95PimesInference` without modifications.

### 3. v8_supcon_best.pth
- **SHA256:** `8E6821B9BA254072FE9459442DF9F01DF0E879B08141A06CF2F3C42E01ED6B52`
- **Size:** 37,959,009 bytes
- **Architecture:** `MultiTaskScalogramV3_v8`
- **Input Shape:**
  - `x_img`: `(1, 3, 128, 1440)`
  - `x_cosmic`: `(1, 2)`
- **Preprocessing:** CWT with `cmor1.5-1.0` (128 scales).
- **Normalization:** Original V8 processing.
- **Output Schema:** `{magnitude: float, detection_prob: float, detection_class: int, azimuth_sin: float, azimuth_cos: float, magnitude_bin_probs: list}`
- **Required Modules:** `app.models.v8_model`, `ScalogramV3_V8_Repository.model.V3_Model_v8`.
- **External Artifacts:** None.
- **Verification:** Loadable via `V8SupConInference`.
