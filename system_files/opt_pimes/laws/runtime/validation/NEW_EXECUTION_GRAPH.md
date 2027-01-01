# New RuntimeKernel Execution Graph

## Entry Point
```
RuntimeKernel.run()
```

## Call Chain
```
RuntimeKernel.run()
│
├─ RuntimeContext(data_root=..., station_codes=...)
├─ StageRegistry.build_pipeline(DEFAULT_PIPELINE_ORDER)
├─ PipelineRunner.execute(context, stage_list)
│   │
│   ├─ 1. HealthStage
│   │   └─ RuntimeValidator.check_checkpoint(), check_device()
│   │
│   ├─ 2. BMKGSyncStage
│   │   └─ 10-step file validation (year, month, day, stations)
│   │
│   ├─ 3. RawDataReaderStage
│   │   └─ BMKGFileReader(CSVParser).read_from_dir(year, month, day, station, data_root)
│   │       └─ Reads CSV → RawStationData (rows, H/D/Z indices, column_names)
│   │
│   ├─ 4. ValidationStage
│   │   └─ RuntimeValidator.validate_station_data(raw_station_data)
│   │
│   ├─ 5. SignalPreprocessingStage                         ← FIXED
│   │   ├─ GeomagneticSignalProcessor(sampling_rate=1.0)
│   │   │   └─ .process_components(H, D, Z, apply_pc3=True)
│   │   ├─ pool_signal(h_pc3, 60)
│   │   └─ Returns: PreprocessedSignal (h_signal, d_signal, z_signal)
│   │
│   ├─ 6. TensorStage                                      ← FIXED
│   │   ├─ V2TensorGenerator().extract_cwt_tensor(h_pool)
│   │   ├─ V2TensorGenerator().extract_cwt_tensor(d_pool)
│   │   ├─ V2TensorGenerator().extract_cwt_tensor(z_pool)
│   │   └─ Returns: TensorData (tensor shape=(3,128,1440))
│   │
│   ├─ 7. InferenceInputStage
│   │   ├─ prepare_cosmic_inputs(kp_norm, dst_norm)
│   │   └─ get_prior_for_station(station_code)
│   │   └─ Returns: ModelInput (image, cosmic, station_id, prior)
│   │
│   ├─ 8. InferenceStage                                   ← FIXED
│   │   └─ InferenceEngine(model).predict(ModelInput)
│   │       └─ model.predict(x_img, x_cosmic, sid, prior)
│   │           └─ V95PimesInference → {detection_prob, azimuth_deg, ...}
│   │
│   ├─ 9. PredictionMetadataStage
│   │   └─ build_prediction_metadata(...)
│   │
│   ├─ 10. PredictionValidatorStage
│   │   └─ Plugin-based validation (probability, azimuth, gate, etc.)
│   │
│   ├─ 11. EvidenceStage
│   │   └─ EvidenceBuilder (no-op, orchestration only)
│   │
│   ├─ 12. FusionStage
│   │   └─ FusionEngine.fuse(stations)
│   │
│   ├─ 13. AlertStage
│   │   └─ AlertEngine.evaluate(fusion_result)
│   │
│   ├─ 14. ArchiveStage
│   │   └─ ArchiveWriter.write(snapshot)
│   │
│   ├─ 15. DatabaseStage
│   │   └─ (requires psycopg2, not in dev env)
│   │
│   └─ 16. MetricsStage
│       └─ MetricsCollector (orchestration only)
│
└─ RuntimeSnapshot (full pipeline state)
```

## Key Characteristics
- 16-stage pipeline with RuntimeKernel orchestration
- CSV parsing: BMKGFileReader + CSVParser (different from legacy read_604rcsv_new_python)
- Per-stage ArtifactLineage, StageManifest
- RuntimeSnapshot with full artifact graph
- RuntimeContext carries state between stages
- Plugin validation system

## Shared Scientific Modules (same as legacy)
| Module | Used By New |
|--------|-------------|
| GeomagneticSignalProcessor | SignalPreprocessingStage |
| V2TensorGenerator | TensorStage |
| V95PimesInference | InferenceStage |
| get_prior_for_station | InferenceInputStage |
| prepare_cosmic_inputs | InferenceInputStage |

## Independent Code (NOT shared with legacy)
- Orchestration: RuntimeKernel → PipelineRunner → 16 stages
- CSV reader: BMKGFileReader + CSVParser (vs read_604rcsv_new_python)
- Stage management: StageRegistry, StageManifest
- Provenance: ArtifactLineage, RuntimeSnapshot
- Validation plugins: PredictionValidatorStage (vs RuntimeValidator)
- Context: RuntimeContext (vs flat function args)
