# PHASE3B CHANNEL PROVENANCE GRAPH

## Full lineage chain

```
BMKG ULF Observatory (P0/not directly audited)
    ↓
ulf1_windows_historical.h5
    key: H_det  → Station H, detrended, windowed (3600 samples)
    key: Z_det  → Station Z, detrended, windowed (3600 samples)
    [D not present in V62]
    evidence: P2 (v62_build_dataset.py line 143-144)
    ↓
compute_log_zh(Z_det, H_det):
    log10( clip( max(|Z_det|,1e-12) / max(|H_det|,1e-12), 1e-10, 1e10 ) )
    EPS = 1e-12
    evidence: P2 (v62_build_dataset.py lines 26-56)
    ↓
np.stack([H_det, Z_det, logzh], axis=1)
    shape per station: (N_windows, 3, 3600)
    evidence: P2 (v62_build_dataset.py line 150)
    ↓
Per-station robust scaling
    (X - median(axis=1)) / IQR(axis=1)
    axis=1 = channel dimension
    evidence: P2 (v62_build_dataset.py lines 153-159)
    ↓
Chronological split:
    train: date <= 20211231
    val:   20211231 < date <= 20221231
    test:  date > 20221231
    evidence: P2 (v62_build_dataset.py lines 70-76)
    ↓
V62_DATASET.h5
    X_train (88111, 3, 3600) float32
    X_val   (695,   3, 3600) float32
    X_test  (1076,  3, 3600) float32
    dates, stations, event_labels (M5.0/5.5/6.0)
```

## Evidence level per edge

| Edge | File | Lines | Evidence |
|------|------|-------|----------|
| ulf1 H_det → channel 0 | v62_build_dataset.py | 143 | P2 |
| ulf1 Z_det → channel 1 | v62_build_dataset.py | 144 | P2 |
| logZH formula | v62_build_dataset.py | 26-56 | P2 |
| stack order [H,Z,logZH] | v62_build_dataset.py | 150 | P2 |
| scaling formula/axis | v62_build_dataset.py | 153-159 | P2 |
| chronological split | v62_build_dataset.py | 22-76 | P2 |
| raw observatory → H_det/Z_det | ulf1 source (not audited) | — | P1 |
