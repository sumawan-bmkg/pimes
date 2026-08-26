# PHASE3B MODEL COMPATIBILITY AUDIT

## Representation Alignment

The frozen V9.5 model and checkpoints were trained on the exact V62 dataset structure:
- Channel 0: $H_{\text{det}}$ (scaled)
- Channel 1: $Z_{\text{det}}$ (scaled)
- Channel 2: $\log_{10}(|Z_{\text{det}}| / |H_{\text{det}}|)$ (scaled)

Input Shape: `(Batch, 3, 3600)`

## Physical Semantics & Channel Coupling

Cross-channel normalization per-timestep rescales the 3 channels relative to their instantaneous median and interquartile range across $H$, $Z$, and $\log_{10}(Z/H)$. 

- **D component**: ABSENT in V62 by design.
- **Channel Coupling**: $H, Z, \log_{10}(Z/H)$ are normalized together, suppressing common-mode amplitude variations while highlighting relative component dominance.

Because frozen weights in `V9_5_Bayesian_Model.py` / `v95_model.py` expect this exact feature geometry, **zero modifications to the tensor or scaling are permitted**.

`V62_PREPROCESSING_COMPATIBILITY = VERIFIED`
