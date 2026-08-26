# PHASE3B LEAKAGE AUDIT

## Temporal leakage in scaling

| Item | Status |
|---|---|
| Scaler uses test windows | **YES — LEAKAGE** |
| Scaler uses val windows | **YES — LEAKAGE** |
| Statistics recomputed each run | **YES** |
| Frozen training-only statistics | **NO** |

## Root cause

In `v62_build_dataset.py`, scaling is applied station-by-station AFTER
all windows for a station are loaded. No split mask is applied before
computing median/IQR. All train/val/test windows participate equally.

## Severity

Mild for deep learning models (scaling is a linear transform).
But formally, test windows influence how training windows are scaled.

## Temporal leakage in detrending

| Item | Status |
|---|---|
| Detrending uses future samples | NO |
| Causal | YES |

## Temporal leakage in log-ratio

| Item | Status |
|---|---|
| Log-ratio uses future samples | NO |
| Causal | YES |

## Label leakage

| Item | Status |
|---|---|
| Event labels use future events | POSSIBLE — needs further audit |
| 30-day lookahead window | Documented in v62_build_dataset.py line 84-87 |
| Windows labeled before the event | YES — by design |
| Windows labeled after the event | NOT by design — needs verification |

## Overall leakage verdict

LEAKAGE_RISK = **TRUE** (scaling)
LEAKAGE_RISK = **LOW** (detrending, log-ratio)
LEAKAGE_RISK = **REQUIRES AUDIT** (label construction edge cases)

## Recommended fix for scaling

If proceeding to replay:
- Compute median/IQR on training windows only per station
- Freeze as static arrays
- Apply same frozen statistics to val/test windows
- Document in PREPROCESSING_CONTRACT.md
