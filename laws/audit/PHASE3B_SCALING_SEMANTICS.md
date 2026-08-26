# PHASE3B SCALING SEMANTICS

## Source

`D:\multi\scalogramv3\debug\mag_v2b_swa\v62\v62_build_dataset.py` lines 153-159

## Implementation

```python
# X_st shape: (N_windows_for_this_station, 3, 3600)
median = np.median(X_st, axis=1, keepdims=True)  # shape: (N, 1, 3600)
q75    = np.percentile(X_st, 75, axis=1, keepdims=True)
q25    = np.percentile(X_st, 25, axis=1, keepdims=True)
iqr    = q75 - q25
iqr    = np.where(iqr < 1e-12, 1e-12, iqr)
X_st   = (X_st - median) / iqr
```

## Mathematical interpretation

`axis=1` on array of shape `(N, 3, 3600)` reduces the **channel dimension**.

Result:

For each window `n` and each time step `t`:

```
m(n, t) = median( X[n, 0, t],  X[n, 1, t],  X[n, 2, t] )
q(n, t) = IQR(    X[n, 0, t],  X[n, 1, t],  X[n, 2, t] )

X'[n, c, t] = ( X[n, c, t] - m(n, t) ) / q(n, t)
```

This is **cross-channel normalization per (window, timestep)**.

This is NOT:
- per-channel normalization over time (standard RobustScaler per channel)
- global normalization
- per-window normalization per channel

## Physical implications

| Question | Answer |
|---|---|
| Can H be interpreted independently? | No — H is scaled relative to the cross-channel median |
| Can Z be interpreted independently? | No — same reason |
| Does scaling mix H and Z? | **YES** — median and IQR are computed across all 3 channels |
| Does scaling mix amplitude and polarization (logZH)? | **YES** — logZH participates in the cross-channel statistics |
| Deterministic? | Yes — per-station batch |
| Station-specific? | Yes — applied independently per station |

## Scope of statistics computation

Statistics are computed per station across ALL windows of that station:
- training windows
- validation windows
- test windows
**all processed together in one batch per station**

## Leakage risk

| Risk | Assessment |
|---|---|
| Temporal leakage | **PRESENT** — test windows contribute to scaling statistics |
| Station leakage | Not applicable — per-station |
| Future information | **YES** — scaler uses future (test-period) windows |
| Classification | LEAKAGE_RISK = TRUE |

## Operational deployment impact

For production inference, this scaler CANNOT be reproduced
at inference time without:
1. All historical windows of the station already loaded, OR
2. Frozen scaler statistics (median/IQR arrays) from training period

The current implementation **does not freeze** scaler statistics.
Statistics are recomputed per-station on the entire available dataset.

## Candidate A vs B

| | Implemented (axis=1) | Standard (axis=2) |
|---|---|---|
| Axis | Channel axis | Time axis |
| Per-channel over time? | No | Yes |
| Mixes channels? | Yes | No |
| Unusual? | Yes | No |
| Physically interpretable per-channel? | No | Yes |
| Leakage via test windows? | Yes | Same risk if not split-aware |
