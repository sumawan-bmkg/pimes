# PHASE3B STEP 2A STATUS

**CONDITIONAL**

## Summary

| Item | Finding |
|---|---|
| Channel 0 | H_det = H - nanmean(H), cross-channel scaled — P2 |
| Channel 1 | Z_det = Z - nanmean(Z), cross-channel scaled — P2 |
| Channel 2 | log10(clip(max(|Z|,1e-12)/max(|H|,1e-12),1e-10,1e10)), cross-channel scaled — P2 |
| axis=1 meaning | Cross-channel normalization per (window, timestep) |
| Scaling causal? | **NO** — test windows participate |
| Detrending causal? | **YES** |
| Temporal leakage | **YES** (scaling) |
| Station leakage | NO |
| D component | Absent from V62 |
| Realtime compatible | **CONDITIONAL** — scaling needs frozen statistics |
| Reproducible on Ubuntu | YES |
| Freeze safe now? | **NO** — scaling leakage must be resolved |

## Gate decision

PREPROCESSING_CONTRACT = **CONDITIONAL**

## Required action before Step 3

Human decision required on ONE of:

**Option A**: Accept current leaky scaling for derived-data audit only,
with explicit disclaimer that it must be replaced for real-data Phase 3C.

**Option B**: Compute frozen split-aware scalers, update V62 ingestion contract,
then proceed to replay with corrected preprocessing.

**Option C**: Use per-channel per-window scaling (no station batch),
eliminating leakage entirely at cost of different representation.

## Absolute prohibitions

- Do NOT modify V62_DATASET.h5 in this phase
- Do NOT proceed to LAWS/ST-LAF replay until human gate decision
- Do NOT retrain model
- Do NOT deploy
