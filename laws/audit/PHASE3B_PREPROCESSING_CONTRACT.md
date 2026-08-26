# PHASE3B PREPROCESSING CONTRACT

## Chain overview

```
BMKG mdata files
(D:/multi/missing/mdata2/{STATION}/S{yy}{mm}{dd}.{STATION}[.gz])
    ↓ read_604rcsv_new_python()
    H_raw, D_raw, Z_raw (float32, ~nT, from binary BMKG format)
    ↓ NaN linear interpolation (per-window, current samples only)
    ↓ Per-window mean subtraction
    H_det = H_raw - nanmean(H_raw[window])  [causal]
    Z_det = Z_raw - nanmean(Z_raw[window])  [causal]
    D_det = D_raw - nanmean(D_raw[window])  [causal, NOT USED in V62]
    → Written to ulf1_windows_historical.h5 as H_det, Z_det
    ↓ compute_log_zh(Z_det, H_det)
    logZH = log10(clip(
                max(|Z_det|, 1e-12) / max(|H_det|, 1e-12),
                1e-10, 1e10
            ))
    ↓ np.stack([H_det, Z_det, logZH], axis=1)
    shape: (N_station_windows, 3, 3600)
    ↓ Per-station cross-channel robust scaling (axis=1)
    m(n,t) = median across channels c at each (n,t)
    q(n,t) = IQR across channels c at each (n,t)
    X'[n,c,t] = (X[n,c,t] - m(n,t)) / q(n,t)
    IQR floor: 1e-12
    ⚠ USES ALL WINDOWS (train+val+test) = LEAKAGE
    ↓ Chronological split
    train: date ≤ 20211231
    val:   20211231 < date ≤ 20221231
    test:  date > 20221231
    ↓
V62_DATASET.h5
    X_train (88111, 3, 3600) float32
    X_val   (695,   3, 3600) float32
    X_test  (1076,  3, 3600) float32
    channel 0 = H_det (scaled)
    channel 1 = Z_det (scaled)
    channel 2 = logZH (scaled)
```

## Per-step parameters

| Step | Formula | Parameters | Axis | State | Leakage | Causal |
|---|---|---|---|---|---|---|
| NaN interp | linear interp | current window | time | none | no | yes |
| Detrend | x - nanmean(x) | window | window | none | no | yes |
| Log-ratio | log10(clip(max(abs(Z),ε)/max(abs(H),ε),1e-10,1e10)) | ε=1e-12 | none | none | no | yes |
| Stack | [H,Z,logZH] | — | — | none | no | yes |
| Robust scale | (x-med)/IQR | floor=1e-12 | **channel** | per-station batch | **YES** | **NO** |
| Split | date cutoff | hard cutoffs | — | none | no | yes |

## Known issues

1. **Scaling leakage**: test windows influence train/val scaling statistics.
2. **Scaling axis unusual**: axis=1 (cross-channel) not standard per-channel.
3. **D component absent**: V62 drops D; operational LAWS needs explicit D handling policy.
4. **Frozen scaler missing**: no frozen per-station scaler stored.

## Answers to required questions

1. Channel 0: H_det = H_raw - nanmean(H_raw), then cross-channel scaled
2. Channel 1: Z_det = Z_raw - nanmean(Z_raw), then cross-channel scaled
3. Channel 2: log10(clip(max(|Z_det|,1e-12)/max(|H_det|,1e-12),1e-10,1e10)), then cross-channel scaled
4. axis=1 = cross-channel (H,Z,logZH) normalization per timestep, not per-channel
5. Scaling statistics: NOT causal — use test windows
6. Detrending: **causal** — per window mean subtraction
7. Temporal leakage: **YES** (scaling only)
8. Station leakage: **NO** (per-station batch)
9. Reproducible on Ubuntu: **YES** — pure Python/NumPy, no platform-specific ops
10. Safe to freeze for operational LAWS: **CONDITIONAL** — scaling must be split-aware first
