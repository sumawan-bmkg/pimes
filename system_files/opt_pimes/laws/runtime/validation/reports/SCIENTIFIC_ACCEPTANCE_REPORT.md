# SCIENTIFIC ACCEPTANCE REPORT

**Generated:** 2026-07-13T00:45:14Z
**Pipeline UUID:** 1783903509034
**Total Time:** 61.5s

## Executive Summary

- Stage Certification: 16/16 PASS
- Artifact Graph: PASS
- Scientific Hash: `38d38a1bf4e83db9ba2f6292b11d1d52`
- Pipeline Fingerprint: `52420f30655bee2c9a894617a576570e`
- Stage Replay: PASS
- Scientific Score: 100.0000%

## Performance

- Pipeline execution: 56.5s
- Total acceptance: 61.5s
- Stations processed: 8

# STAGE CERTIFICATION REPORT

| Stage | Status | Score | Hash | Time (ms) | Input | Output |
|-------|--------|-------|------|-----------|-------|--------|
| Health | PASS | 100.0% | `e3b0c44298fc` | 0 | 0 | 0 |
| BMKGSync | PASS | 100.0% | `e3b0c44298fc` | 0 | 0 | 0 |
| RawDataRead | PASS | 100.0% | `9ca401decfb8` | 0 | 17 | 0 |
| Validation | PASS | 100.0% | `8a8bc13e5394` | 0 | 17 | 17 |
| Preprocessor | PASS | 100.0% | `d3057fa94e43` | 0 | 17 | 2 |
| Tensor | PASS | 100.0% | `13cd7d647085` | 0 | 2 | 2 |
| InferenceInput | PASS | 100.0% | `bc23df39b4ed` | 0 | 2 | 0 |
| Inference | PASS | 100.0% | `36a069af9f16` | 0 | 2 | 2 |
| PredictionMetadata | PASS | 100.0% | `e3b0c44298fc` | 0 | 0 | 0 |
| PredictionValidator | PASS | 100.0% | `a66ec9f58370` | 0 | 2 | 2 |
| Evidence | PASS | 100.0% | `2d807ebf78ed` | 0 | 2 | 2 |
| Fusion | PASS | 100.0% | `4f8898ab5048` | 0 | 2 | 0 |
| Alert | PASS | 100.0% | `e3b0c44298fc` | 0 | 0 | 0 |
| Archive | PASS | 100.0% | `e3b0c44298fc` | 0 | 0 | 0 |
| Database | PASS | 100.0% | `e3b0c44298fc` | 0 | 0 | 0 |
| Metrics | PASS | 100.0% | `e3b0c44298fc` | 0 | 0 | 0 |

**16/16 stages PASS — Verdict: PASS**


# ARTIFACT GRAPH REPORT

**Verdict:** PASS

- Total nodes: 8
- Valid nodes: 8
- Broken chains: 0
- Missing: 0
- Duplicate UUIDs: 0

## Expected Chain
  [PASS] RawDataRead
    |
    v
  [PASS] Validation
    |
    v
  [PASS] Preprocessor
    |
    v
  [PASS] Tensor
    |
    v
  [PASS] Inference
    |
    v
  [PASS] Evidence
    |
    v
  [PASS] Fusion
    |
    v
  [PASS] Alert

**Verdict: PASS**

# PIPELINE FINGERPRINT

**Generated:** 2026-07-13T00:45:14.015705+00:00
**Fingerprint:** `52420f30655bee2c9a894617a576570e070cb6f974406abff4d8b94c2f03a8b7`

## Components

- Reader: `1.0`
- PC3: `1.0`
- Tensor: `1.0`
- Fusion: `1.0`
- Checkpoint: ``
- Git: `66bead3`

## Parameters

- Sampling Rate: `1.0 Hz`
- Pool Size: `60`
- Wavelet: `cmor1.5-1.0`
- CWT Scales: `128`
- CWT Width: `1440`
- Normalization: `minmax`
- Tensor Shape: `(3, 128, 1440)`

## Processor Chain

```
LegacyReaderAdapter→GeomagneticSignalProcessor→V2TensorGenerator→PimesNet→FusionEngine
```

## Stations: 17

`ALR,AMB,CLP,GTO,LPS,LWK,MLB,PLU,SBG,SKB,SMI,SRG,SRO,TNT,TRD,TRT,YOG`


## Scientific Acceptance Score

| Stage | Weight | Score | Weighted | Status |
|-------|--------|-------|----------|--------|
| Health | 0% | 100.00 | 0.0000 | PASS |
| BMKGSync | 0% | 100.00 | 0.0000 | PASS |
| RawDataRead | 15% | 100.00 | 15.0000 | PASS |
| Validation | 10% | 100.00 | 10.0000 | PASS |
| Preprocessor | 20% | 100.00 | 20.0000 | PASS |
| Tensor | 20% | 100.00 | 20.0000 | PASS |
| InferenceInput | 0% | 100.00 | 0.0000 | PASS |
| Inference | 20% | 100.00 | 20.0000 | PASS |
| PredictionMetadata | 0% | 100.00 | 0.0000 | PASS |
| PredictionValidator | 0% | 100.00 | 0.0000 | PASS |
| Evidence | 5% | 100.00 | 5.0000 | PASS |
| Fusion | 10% | 100.00 | 10.0000 | PASS |
| Alert | 0% | 100.00 | 0.0000 | PASS |
| Archive | 0% | 100.00 | 0.0000 | PASS |
| Database | 0% | 100.00 | 0.0000 | PASS |
| Metrics | 0% | 100.00 | 0.0000 | PASS |

**Overall: 100.0000%**
**Verdict: PASS**

---

## Final Verdict: **READY FOR UBUNTU PRODUCTION**