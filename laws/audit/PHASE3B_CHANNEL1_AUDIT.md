# PHASE3B CHANNEL 1 AUDIT

## Status

VERIFIED (P2 source code evidence)

## Source

`v62_build_dataset.py`

- Line 144: `z = np.array(f_in['Z_det'][st_indices], dtype=np.float32)`
- Line 150: `X_st = np.stack([h, z, logzh], axis=1)`

## Channel identity

Channel 1 = **Z_det** (detrended Z component from ulf1_windows_historical.h5, dataset key `Z_det`)

## Transformations applied

1. Cast to float32
2. Same per-station robust scaling as channel 0

## Provenance level

**P2** — source code confirmed. P4 not verified.
