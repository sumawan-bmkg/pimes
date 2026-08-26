# PHASE3B WINDOWING AUDIT

## Source file

`ulf1_windows_historical.h5`

Path: `D:\multi\scalogramv3\debug\mag_v2b_swa\ulf1\ulf1_windows_historical.h5`

## Window length observed

3600 samples per window (V62 X shape: N, 3, 3600)

## Sampling interval

Unknown from V62 alone. ulf1 source not directly audited in this step.
If BMKG ULF standard: 1 Hz → 3600 s = 1 hour window.
If 1-minute resolution: 3600 min = 60 hours.
Must be recovered from ulf1 metadata in Step 2.

## Channel transformation timing

log10(Z/H) computed from H_det / Z_det **before** windowing (windows already in ulf1).
Scaling applied **after** log transform.

## Overlap policy

Not documented in v62_build_dataset.py. Must be recovered from ulf1 source.
