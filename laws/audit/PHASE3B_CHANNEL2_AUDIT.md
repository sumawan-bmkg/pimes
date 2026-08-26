# PHASE3B CHANNEL 2 AUDIT

## Status

VERIFIED_FORMULA (P2 source code evidence)
NUMERICAL_RECONSTRUCTION = BLOCKED (index mapping complexity)

## Source

`v62_build_dataset.py`

- Lines 26-27: `EPS = 1e-12`
- Lines 50-56:

```python
def compute_log_zh(z, h):
    abs_h = np.maximum(np.abs(h), EPS)
    abs_z = np.maximum(np.abs(z), EPS)
    ratio = abs_z / abs_h
    ratio = np.clip(ratio, 1e-10, 1e10)
    return np.log10(ratio)
```

- Line 147: `logzh = compute_log_zh(z, h).astype(np.float32)`
- Line 150: `X_st = np.stack([h, z, logzh], axis=1)`

## Exact formula

```
channel_2_raw = log10( clip( max(|Z_det|, 1e-12) / max(|H_det|, 1e-12) , 1e-10, 1e10 ) )
```

Then per-station robust scaling applied (same as channels 0 and 1).

## Candidate formula tested in Step 1 (failed)

`log10(abs(Z)/abs(H))` with eps=1e-6.

## Reason for Step 1 failure

Incorrect epsilon (1e-6 vs actual 1e-12), clip not applied, and scaling not correctly reproduced.
Failure was NOT a sign that channel 2 is not logZH.

## Provenance level

**P2** — source code confirmed. Numerical reconstruction BLOCKED (not FAILED).
