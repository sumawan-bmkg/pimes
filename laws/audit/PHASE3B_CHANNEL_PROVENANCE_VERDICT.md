# PHASE3B CHANNEL PROVENANCE VERDICT

## PHASE 3B STEP 1A STATUS

**CONDITIONAL**

## Verdict

**VERIFIED_H_Z_TRANSFORMED_LOGZH**

## Summary

| Item | Finding |
|------|---------|
| Channel 0 | H_det (detrended H) — P2 verified |
| Channel 1 | Z_det (detrended Z) — P2 verified |
| Channel 2 | log10(clip(max(|Z_det|,1e-12)/max(|H_det|,1e-12), 1e-10, 1e10)) — P2 verified |
| Scaling | Per-station robust scaling axis=1 — P2 verified |
| Epsilon | 1e-12 — P2 verified |
| Chronological split | train 2018-2021 / val 2022 / test 2023 — P2 verified |
| D component | Absent. V62 has H/Z/logZH only |
| Numerical reconstruction | BLOCKED (index mapping), not FAILED |
| V62 SHA256 | `f3a7f9fadb247912c0942de74f95e072ce523bacdc1ed9d8f78e136bb935791d` |
| Raw provenance P4 | NOT VERIFIED (ulf1 source not traced to BMKG raw) |

## Why Step 1 failed

Step 1 used eps=1e-6, no clip, and approximate scaling. The formula was correct in nature.
The code explicitly states eps=1e-12 and applies clipping to [1e-10, 1e10].

## Limitations

1. Raw H/D/Z P4 provenance still unverified. V62 = derived (P2 at best).
2. No D component. V62 uses H/Z/logZH only.
3. Scaling axis unusual (axis=1 = channels, not time). Not a bug, but unconventional.
4. Numerical reconstruction blocked by index complexity.
5. ulf1_windows_historical.h5 detrending method not yet audited.

## Gate decision

CONDITIONAL — human review required before Step 2.

Phase 3B derived-data replay CAN proceed on these channels with explicit:
- documentation that D is absent
- documentation that channels are P2 derived, not P4 raw
- documentation that ulf1 detrending is not yet audited

## Recommendation for Step 2

Proceed to Step 2 (channel/provenance audit depth + ulf1 detrending audit) conditional on human approval.

DO NOT proceed to replay yet.
DO NOT modify checkpoint.
DO NOT call this raw observational validation.
