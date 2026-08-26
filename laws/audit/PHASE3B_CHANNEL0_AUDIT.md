# PHASE3B CHANNEL 0 AUDIT

## Status

VERIFIED (P2 source code evidence)

## Source

`D:\multi\scalogramv3\debug\mag_v2b_swa\v62\v62_build_dataset.py`

- Line 16: `H5_PATH = 'd:/multi/scalogramv3/debug/mag_v2b_swa/ulf1/ulf1_windows_historical.h5'`
- Line 143: `h = np.array(f_in['H_det'][st_indices], dtype=np.float32)`
- Line 150: `X_st = np.stack([h, z, logzh], axis=1)`

## Channel identity

Channel 0 = **H_det** (detrended H component from ulf1_windows_historical.h5, dataset key `H_det`)

## Transformations applied

1. Cast to float32
2. Per-station robust scaling: `X = (X - median(axis=1)) / IQR(axis=1)`
   where axis=1 = channel axis on shape (N_windows, 3, 3600)

## Provenance level

**P2** — source code confirmed. P4 (raw observatory observation) not verified.

## Scale after robust transform

Data is approximately zero-centered with IQR ~1. Actual range depends on per-station signal variability.
