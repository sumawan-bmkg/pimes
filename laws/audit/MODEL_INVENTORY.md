# MODEL INVENTORY
## LAWS Models
- `V9.5` Champion Model (Primary target)
- `V9.5` OptA Model (Alternative target)
- `V8` SupCon Model (Legacy)

## Magnitude Regression (Downstream)
- LightGBM regression (`lgbm_mag_regression_v2_stable.pkl`)
- LightGBM hub 7d (`lgbm_mag_regression_hub7d.pkl`)
- LightGBM tuned (`lgbm_mag_regression_v3_tuned.pkl`)

## Ancillary Models
- Quantile models (`quantile_p10`, `quantile_p50`, `quantile_p90`)
- Readout head (`readout_head.joblib`)
- Scalers (`quantile_scaler.joblib`, `readout_scaler.joblib`)

## Embeddings / Indexes
- FAISS index (`faiss_laws.index`)

Model execution relies on `generate_runtime_tensor.py` and `RuntimePredictor`.
