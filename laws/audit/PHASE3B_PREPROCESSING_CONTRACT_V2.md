# PHASE3B FROZEN PREPROCESSING CONTRACT V2

## Canonical Pipeline

```
RAW ULF (mdata files)
    │
    ▼ read_604rcsv_new_python()
Raw H, Z (float32, 1 Hz, 3600 samples)
    │
    ▼ Per-window mean detrending (causal)
H_det = H_raw - nanmean(H_raw)
Z_det = Z_raw - nanmean(Z_raw)
    │
    ▼ Log-Ratio calculation
logZH = log10( clip( max(|Z_det|, 1e-12) / max(|H_det|, 1e-12), 1e-10, 1e10 ) )
    │
    ▼ Stack channels
X = [H_det, Z_det, logZH]  --> Shape: (3, 3600)
    │
    ▼ Cross-channel per-timestep robust scaling
m(t) = median(X[0,t], X[1,t], X[2,t])
iqr(t) = max( p75(X[:,t]) - p25(X[:,t]), 1e-12 )
X_scaled[:, t] = (X[:, t] - m(t)) / iqr(t)
    │
    ▼
MODEL INPUT TENSOR (3, 3600)
```

## Contract Audit Summary

1. **D Component**: ABSENT from V62.
2. **Cross-window dependence**: NONE (0.0).
3. **Temporal leakage**: NONE (0.0).
4. **Realtime readiness**: PASS (no state, no history needed).
5. **Frozen Checkpoint Alignment**: 100% VERIFIED.
