# PHASE3B SCALING AUDIT

## Formula

```python
median = np.median(X_st, axis=1, keepdims=True)  # axis=1 = channel axis
q75    = np.percentile(X_st, 75, axis=1, keepdims=True)
q25    = np.percentile(X_st, 25, axis=1, keepdims=True)
iqr    = q75 - q25
iqr    = np.where(iqr < 1e-12, 1e-12, iqr)
X_st   = (X_st - median) / iqr
```

Source: `v62_build_dataset.py` lines 153–159.

## Critical notes

- Axis = 1 (channel dimension) on array of shape `(N_windows, 3, 3600)`
- This means median/IQR is computed across the 3 channels per (window, timestep)
- This is an unusual normalization — NOT per-channel over time
- Applied **per-station** after computing all windows for that station
- Applied AFTER log transform, BEFORE channel assembly into V62

## Timing

AFTER formula computation, BEFORE split routing.

## Scope

Per-station (not global, not per-day, not per-window independently).

## Epsilon for IQR

1e-12 (applied when IQR < 1e-12)

## Provenance level

**P2** confirmed from source code.
