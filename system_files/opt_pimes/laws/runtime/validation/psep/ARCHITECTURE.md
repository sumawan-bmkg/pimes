# Production Scientific Equivalence Program (PSEP)
# Architecture Overview

## Structure
```
validation/psep/
├── __init__.py           # Package marker
├── __main__.py           # Orchestrator CLI
├── config.py             # Config, paths, constants
├── hash.py               # 3-level hashing (artifact → stage → pipeline)
├── comparator.py         # Per-stage comparison engine
├── statistics.py         # Statistical tests (RMSE, MAE, Pearson, etc.)
├── collector_validator.py# Collector stress tests
├── shadow.py             # Shadow mode orchestrator
├── score.py              # Scientific Score calculator
├── evidence.py           # Evidence package builder
├── reporter.py           # All report generators
└── reports/              # Generated reports
    ├── manifest.json
    ├── EXECUTIVE_EQUIVALENCE_REPORT.md
    ├── PER_STAGE_DELTA.csv
    ├── PIPELINE_HASH_REPORT.md
    └── ...
```

## Pipeline Comparison Model

```
Pipeline A (Legacy)          Pipeline B (RuntimeKernel)
     │                              │
     ├── Raw Reader                 ├── Raw Reader    
     ├── Validation                 ├── Validation
     ├── PC3 Filter                 ├── PC3 Filter
     ├── Wavelet                    ├── Wavelet
     ├── Tensor                     ├── Tensor
     ├── Inference                  ├── Inference
     ├── Prediction Meta            ├── Prediction Meta
     ├── Evidence                   ├── Evidence
     ├── Fusion                     ├── Fusion
     ├── Alert                      ├── Alert
     ├── Archive                    ├── Archive
     └── Database                   └── Database
          │                              │
          └─────────── COMPARE ──────────┘
                         │
               Per-stage metrics:
               RMSE, MAE, Pearson, Cosine,
               MaxAbsErr, MeanDiff, StdDiff,
               ArtifactHash, SHA256
```

## 3-Level Hashing
- **Level 1 (Artifact)**: SHA256 of each artifact's deterministic content
- **Level 2 (Stage)**: SHA256 of all artifact hashes in a stage
- **Level 3 (Pipeline)**: SHA256 of all stage hashes

## Acceptance Criteria
| Stage | Criterion |
|-------|-----------|
| Raw | Bit-identical |
| Validation | Bit-identical |
| PC3 | Bit-identical |
| Tensor | RMSE < 1e-12 |
| Prediction Probability | diff < 1e-8 |
| Magnitude | diff < 1e-8 |
| Azimuth | diff < 0.001° |
| Fusion | Identical |
| Alert | Identical |
| Scientific Hash | Identical |
| Pipeline Fingerprint | Identical |

## RC2 Readiness Gates
1. Scientific Equivalence meets all acceptance criteria
2. Shadow Mode 14 days complete with no significant difference
3. Collector validated on all operational scenarios
4. Scientific Score ≥ 99.9%
5. No critical findings open in Root Cause Tree
6. Evidence Package complete, consistent, reproducible
7. ERB decision: APPROVE
