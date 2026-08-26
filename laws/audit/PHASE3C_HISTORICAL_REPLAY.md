# PHASE3C HISTORICAL REPLAY

## Chronological Replay Setup

- **Development Period (Train)**: 2018-2021 (88111 windows)
- **Calibration Period (Val)**: 2022 (695 windows)
- **Final Untouched Test Period**: 2023 (1076 windows)

## Chronological Integrity

- Zero random shuffling across splits.
- Thresholds calibrated exclusively on Train/Val, then frozen for 2023 Test.
