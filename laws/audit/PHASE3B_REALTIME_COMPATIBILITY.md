# PHASE3B REALTIME COMPATIBILITY

## Detrending

Status: **COMPATIBLE**

Mean subtraction per window uses only current-window samples.
No future data required.

## Log-ratio (channel 2)

Status: **COMPATIBLE**

Computed from the same window's H_det and Z_det only.

## Scaling (axis=1)

Status: **INCOMPATIBLE FOR NAIVE DEPLOYMENT**

The current scaler requires all historical windows per station to be
loaded simultaneously. This is not feasible at real-time inference.

To be realtime-compatible, one of these must be implemented:

1. **Freeze** per-station median and IQR arrays computed on training data only.
2. **Replace** axis=1 scaling with per-channel per-window scaling (no station batch).
3. **Document** that scaling is skipped at inference and handled differently.

None of these are currently implemented or documented.

## Station stationarity assumption

The scaler assumes stationarity within a station's signal distribution.
This may not hold across geomagnetic storm periods or multi-year shifts.

## Summary

| Step | Realtime Compatible? |
|---|---|
| Detrending (mean subtraction) | YES |
| Log-ratio computation | YES |
| Per-station axis=1 robust scaling | **NO** — needs frozen statistics |
| Operational deployment | BLOCKED until scaling solution chosen |
