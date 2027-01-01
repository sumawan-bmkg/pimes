# Pipeline Difference Analysis

## Independent Execution Paths

| Layer | Legacy (inference.py) | New (RuntimeKernel) | Shared? |
|-------|----------------------|---------------------|---------|
| **Orchestration** | run_inference() flat chain | RuntimeKernel → PipelineRunner → 16 stages | NO |
| **CSV Reader** | read_604rcsv_new_python() | BMKGFileReader(CSVParser) | NO |
| **CSV Parser** | Custom BMKG 604 CSV | CSVParser (BMKGFileReader) | NO |
| **Signal Processing** | GeomagneticSignalProcessor | GeomagneticSignalProcessor | YES |
| **Temporal Pooling** | pool_signal(60) | pool_signal(60) | YES |
| **CWT Tensor** | V2TensorGenerator.extract_cwt_tensor() | V2TensorGenerator.extract_cwt_tensor() | YES |
| **Cosmic Input** | prepare_cosmic_inputs() | prepare_cosmic_inputs() | YES |
| **Station Prior** | get_prior_for_station() | get_prior_for_station() | YES |
| **Model** | V95PimesInference | V95PimesInference | YES |
| **Validation** | RuntimeValidator (validate_tensor, validate_cosmic) | PredictionValidatorStage (plugin-based) | NO |
| **Metadata** | build_prediction_metadata() | build_prediction_metadata() | YES |
| **Fusion** | NOT in legacy single-station | FusionEngine | NEW ONLY |
| **Alert** | NOT in legacy single-station | AlertEngine | NEW ONLY |
| **Archive** | NOT in legacy single-station | ArchiveWriter | NEW ONLY |
| **Provenance** | None | ArtifactLineage, RuntimeSnapshot | NEW ONLY |
| **Context** | Function arguments | RuntimeContext | NO |

## What Proves Scientific Equivalence

The key scientific path is:
```
CSV → Signal Processing → Pooling → CWT Tensor → Inference → Prediction
```

This path uses identical scientific modules:
- GeomagneticSignalProcessor (PC3 bandpass, detrend, baseline)
- V2TensorGenerator (morlet CWT, 128 scales, log-spaced)
- V95PimesInference (trained model, same checkpoint)

**The orchestration (inference.py vs RuntimeKernel) is independent.**
**The scientific modules are shared (by design).**

## Independent Verification Points

| Artifact | Legacy Source | New Source | Comparison |
|----------|--------------|------------|------------|
| Parsed H/D/Z | read_604rcsv_new_python() | BMKGFileReader | Compare raw arrays |
| Filtered H/D/Z | GeomagneticSignalProcessor | GeomagneticSignalProcessor | Compare h_pc3, d_pc3, z_pc3 |
| Pooled signal | pool_signal(60) | pool_signal(60) | Compare h_pool, d_pool, z_pool |
| CWT tensor | V2TensorGenerator | V2TensorGenerator | Compare (3,128,1440) |
| Station ID | get_prior_for_station | get_prior_for_station | Compare sid_int |
| Prior vector | get_prior_for_station | get_prior_for_station | Compare prior_vec |
| Cosmic input | prepare_cosmic_inputs | prepare_cosmic_inputs | Compare x_cosmic |
| Prediction | model.predict() | model.predict() | Compare prob/azimuth/gate |

## Remaining Differences

1. **CSV Reader**: Legacy uses `read_604rcsv_new_python` (production VM only), new uses `BMKGFileReader(CSVParser)`. Must verify both produce identical H/D/Z arrays.
2. **Validation**: Legacy has `RuntimeValidator.validate_tensor/validate_cosmic`. New has `PredictionValidatorStage` (plugin-based). Different mechanism, different coverage.
3. **Fusion/Alert/Archive**: Only in new pipeline. Legacy operates per-station only. Not comparable for single-station runs.

## Conclusion

Both pipelines execute independently from their own entry points.
They share correct scientific modules by design (same trained model, same signal processing).
Certification proves: different orchestration → same scientific result.
