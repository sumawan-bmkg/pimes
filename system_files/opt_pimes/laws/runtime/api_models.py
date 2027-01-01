from typing import Optional

from pydantic import BaseModel


class RuntimeInfo(BaseModel):
    service: str
    version: str
    model: str
    time: str


class RuntimeBatch(BaseModel):
    id: int
    run_time: str
    model: str
    total: int
    success: int
    missing: int
    failed: int
    created_at: str


class RuntimeStatistics(BaseModel):
    total_batches: int
    processed: int
    success: int
    missing: int
    failed: int


class PredictionRecord(BaseModel):

    station: str
    status: str

    detection_prob: Optional[float] = None
    detection_class: Optional[int] = None

    azimuth_deg: Optional[float] = None
    azimuth_sin: Optional[float] = None
    azimuth_cos: Optional[float] = None

    gate_value: Optional[float] = None

    prediction: Optional[dict] = None

    error: Optional[str] = None

