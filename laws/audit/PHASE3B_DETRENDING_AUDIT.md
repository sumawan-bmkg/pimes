# PHASE3B DETRENDING AUDIT

## Source

`D:\multi\scalogramv3\debug\mag_v2b_swa\ulf1\_step2_rebuild_cache.py` lines 156-158

## Implementation

```python
h_det = h_win - np.nanmean(h_win)   # per-window mean subtraction
d_det = d_win - np.nanmean(d_win)
z_det = z_win - np.nanmean(z_win)
```

## Mathematical definition

```
H_det(t) = H(t) - mean( H[0 : WIN_LEN] )
```

where the mean is computed from the **current window only**.

## Parameters

| Parameter | Value | Source |
|---|---|---|
| Window length | 3600 samples | Line 38: `WIN_LEN = 3600` |
| Stride | 1800 samples | Line 39: `STRIDE = 1800` |
| Min coverage | 0.5 | Line 40: `MIN_COVERAGE = 0.5` |
| Algorithm | Mean subtraction | Lines 156-158 |
| Polynomial order | 0 (constant subtraction only) | — |
| Boundary behavior | No padding — window is complete | — |
| NaN handling | Linear interpolation before detrend | Lines 150-155 |

## Causality

| Property | Value |
|---|---|
| Causal? | **YES** — uses only samples within the current window |
| Future samples used? | **NO** |
| Centered filter? | **NO** |
| REALTIME_COMPATIBILITY | **COMPATIBLE** |

## Source data

Files: `D:/multi/missing/mdata2/{STATION}/S{yy}{mm}{dd}.{STATION}[.gz]`

Read via `read_604rcsv_new_python` from `read_mdata.py`.

This is the BMKG binary/CSV geomagnetic data format.
H, D, Z are returned directly from the reader (nT units assumed).

## H_raw vs H_det

| Key | Content |
|---|---|
| `H_raw` | Raw H as read from mdata file |
| `H_det` | H_raw - nanmean(H_raw[window]) |
| `Z_raw` | Raw Z |
| `Z_det` | Z_raw - nanmean(Z_raw[window]) |
| `D_det` | Present in ulf1 HDF5, absent in V62 |

## What was lost from raw to V62

- D component entirely discarded at V62 level
- Raw H/Z available in ulf1 HDF5 as `H_raw` / `Z_raw`
- Station and date available in metadata CSV
