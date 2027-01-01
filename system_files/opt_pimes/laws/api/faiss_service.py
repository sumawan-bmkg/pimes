"""
LAWS API v1.0.0 — Production Ready
====================================
- Quantile magnitude bounds (p10/p50/p90)
- Weighted HGBR readout head
- FAISS k-NN analogues
- Hysteresis status gating
"""
import json, time
from pathlib import Path
from typing import List, Optional
from datetime import datetime
import numpy as np, faiss, joblib
from fastapi import FastAPI
from pydantic import BaseModel, Field

LAWS = Path(__file__).resolve().parents[1]
MIN_HOLD_STEPS = 10

class EnvironmentalFactors(BaseModel):
    kp_index: float = Field(..., ge=0, le=10)
    dst_index: float

class LAWSRequest(BaseModel):
    station_code: str
    timestamp: str
    environmental_factors: EnvironmentalFactors
    latent_vector: List[float] = Field(..., min_length=128, max_length=128)
    local_inference_status: str

class MagnitudeEstimate(BaseModel):
    value: float
    lower_bound_p10: float
    upper_bound_p90: float

class LAWSResponse(BaseModel):
    timestamp: str
    lithosphere_activity_index: dict
    magnitude_assistance: dict

app = FastAPI(title="LAWS API", version="1.0.0")
STATE = {}

@app.on_event("startup")
def startup():
    idx = faiss.read_index(str(LAWS / "checkpoints/faiss_laws.index"))
    with open(str(LAWS / "checkpoints/api_meta.json")) as f:
        m = json.load(f)
    STATE['index'] = idx
    STATE['VI'] = np.linalg.inv(np.array(m['cov_reg']))
    STATE['centroid'] = np.array(m['centroid'])
    STATE['threshold_p95'] = m['threshold_p95']
    STATE['mag_list'] = np.array(m['mag_list'])
    # Quantile models
    STATE['q10'] = joblib.load(str(LAWS / "checkpoints/quantile_p10.joblib"))
    STATE['q50'] = joblib.load(str(LAWS / "checkpoints/quantile_p50.joblib"))
    STATE['q90'] = joblib.load(str(LAWS / "checkpoints/quantile_p90.joblib"))
    STATE['scaler'] = joblib.load(str(LAWS / "checkpoints/quantile_scaler.joblib"))
    STATE['hyst_step'] = 0
    STATE['hyst_hold'] = 0
    STATE['hyst_status'] = "QUIET"
    print(f"[LAWS v1.0.0] Index={idx.ntotal}v, Quantile=HGBR, Hysteresis=ON")

def get_status_hyst(md, th, step):
    def basic(m):
        if m < th * 0.5: return "QUIET"
        elif m < th: return "MONITOR"
        elif m < th * 2: return "REVIEW"
        else: return "ALERT"
    raw = basic(md)
    prev = STATE['hyst_status']
    hold_start = STATE['hyst_hold']
    if prev == "ALERT":
        if step - hold_start <= MIN_HOLD_STEPS: return "ALERT"
        if md < th * 0.5: return "QUIET"
        if md < th: return "MONITOR"
        if md < th * 1.5: return "REVIEW"
        return raw
    elif prev == "REVIEW":
        if step - hold_start <= MIN_HOLD_STEPS // 2: return "REVIEW"
        return raw
    else:
        return raw

@app.post("/api/v1/magnitude-assistance", response_model=LAWSResponse)
def magnitude_assistance(req: LAWSRequest):
    vec = np.array(req.latent_vector)
    # LAI
    d = vec - STATE['centroid']
    md = float(np.sqrt(d @ STATE['VI'] @ d))
    # Hysteresis
    step = STATE['hyst_step']
    new_status = get_status_hyst(md, STATE['threshold_p95'], step)
    if new_status != STATE['hyst_status']:
        STATE['hyst_hold'] = step
    STATE['hyst_status'] = new_status
    STATE['hyst_step'] = step + 1
    # Magnitude
    if new_status in ("REVIEW", "ALERT"):
        v_s = STATE['scaler'].transform(vec.astype('float32').reshape(1, -1))
        p10 = float(STATE['q10'].predict(v_s)[0])
        p50 = float(STATE['q50'].predict(v_s)[0])
        p90 = float(STATE['q90'].predict(v_s)[0])
        est_obj = MagnitudeEstimate(value=round(p50, 2), lower_bound_p10=round(p10, 2), upper_bound_p90=round(p90, 2))
    else:
        est_obj = MagnitudeEstimate(value=None, lower_bound_p10=None, upper_bound_p90=None)
    # FAISS analogues
    v32 = vec.astype('float32').reshape(1, -1)
    d_, i_ = STATE['index'].search(v32, 21)
    an = [
        {"event_name": f"EQ#{int(i_[0][1:21][j])}",
         "magnitude": float(STATE['mag_list'][i_[0][1:21][j]]),
         "similarity_score": float(d_[0][1:21][j])}
        for j in range(min(3, len(d_[0])-1))
    ]
    return LAWSResponse(
        timestamp=datetime.utcnow().isoformat() + "Z",
        lithosphere_activity_index={
            "mahalanobis_distance": round(md, 4),
            "threshold_p95": STATE['threshold_p95'],
            "system_status": new_status,
            "hysteresis_active": True,
        },
        magnitude_assistance={
            "estimated_magnitude": est_obj.model_dump() if new_status in ("REVIEW","ALERT") else None,
            "method": "Quantile HGBR (p10/p50/p90) + FAISS k-NN analogues",
            "historical_analogues": an,
        }
    )

@app.get("/api/v1/health")
def health():
    return {"status": "operational", "version": "1.0.0", "vectors": STATE.get('index') and STATE['index'].ntotal}
