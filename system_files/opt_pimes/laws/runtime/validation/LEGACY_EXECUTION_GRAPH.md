# Legacy Execution Graph

## Entry Point
```
inference.py:run_inference(checkpoint_path, year, month, day, station_code, data_root)
```

## Call Chain
```
run_inference()
│
├─ generate_runtime_tensor(year, month, day, station, data_root)
│   ├─ read_604rcsv_new_python(year, month, day, stn, path)
│   │   └─ Parses BMKG 604 CSV → dict with keys: H, D, Z (np.ndarray, 86400 each)
│   ├─ GeomagneticSignalProcessor(sampling_rate=1.0)
│   │   └─ .process_components(H, D, Z, apply_pc3=True)
│   │       └─ gap_fill → detrend → baseline → PC3 bandpass
│   │       └─ Returns: h_pc3, d_pc3, z_pc3 (86400 each)
│   ├─ pool_signal(h_pc3, 60) → h_pool (1440)
│   ├─ pool_signal(d_pc3, 60) → d_pool (1440)
│   ├─ pool_signal(z_pc3, 60) → z_pool (1440)
│   ├─ V2TensorGenerator().extract_cwt_tensor(h_pool) → h_cwt (128, 1440)
│   ├─ V2TensorGenerator().extract_cwt_tensor(d_pool) → d_cwt (128, 1440)
│   ├─ V2TensorGenerator().extract_cwt_tensor(z_pool) → z_cwt (128, 1440)
│   └─ np.stack([h_cwt, d_cwt, z_cwt]).astype(float32) → tensor (3, 128, 1440)
│
├─ prepare_cosmic_inputs(kp_norm, dst_norm) → x_cosmic (1, 2)
│
├─ RuntimeValidator.validate_tensor(tensor)     ← NO equivalent in new pipeline
├─ RuntimeValidator.validate_cosmic(x_cosmic)   ← NO equivalent in new pipeline
│
├─ predictor.predict_station(tensor, station_code, x_cosmic)
│   ├─ prepare_station_inputs(station_code)
│   │   └─ get_prior_for_station(station_code, device)
│   │   └─ Returns: station_id (1,), prior_vec (1, 360)
│   └─ predict(tensor, x_cosmic, station_id, prior_vec)
│       └─ x_img = torch.from_numpy(tensor).unsqueeze(0).float()
│       └─ model.predict(x_img, x_cosmic, station_id, prior_vec)
│           └─ V95PimesInference → {detection_prob, azimuth_deg, gate_value, ...}
│
└─ build_prediction_metadata(prediction, station, checkpoint, kp, dst, time_ms)
```

## Key Characteristics
- Flat function chain, no stages, no context, no artifact tracking
- CSV parsing: `read_604rcsv_new_python` (custom BMKG parser)
- Tensor generation: `generate_runtime_tensor` (monolithic function)
- Inference: `RuntimePredictor` → `V95PimesInference`
- Output: dict with prediction + metadata
- No provenance, no lineage, no stage manifests

## Shared Scientific Modules
| Module | Used By Legacy | Used By New |
|--------|---------------|-------------|
| GeomagneticSignalProcessor | Yes (via generate_runtime_tensor) | Yes (via SignalPreprocessingStage) |
| V2TensorGenerator | Yes (via generate_runtime_tensor) | Yes (via TensorStage) |
| V95PimesInference | Yes (via RuntimePredictor) | Yes (via InferenceStage) |
| get_prior_for_station | Yes (via predictor.py) | Yes (via InferenceInputStage) |
| prepare_cosmic_inputs | Yes (via inference.py) | Yes (via InferenceEngine) |
| read_604rcsv_new_python | Yes | NO (uses BMKGFileReader+CSVParser) |
| RuntimeValidator | Yes | NO (uses PredictionValidatorStage) |

## Independent Code (NOT shared)
- Orchestration: inference.py (flat functions)
- CSV reader: read_604rcsv_new_python
- Tensor pipeline: generate_runtime_tensor (monolithic)
- Metadata: build_prediction_metadata
