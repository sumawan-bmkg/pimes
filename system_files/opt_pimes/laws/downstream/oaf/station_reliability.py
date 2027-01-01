"""
OAF V1 — Station Reliability Evaluator.
"""
class StationReliabilityEvaluator:
    def __init__(self, mode="BASELINE_EQUAL_WEIGHT"):
        self.mode = mode

    def evaluate_quality(self, station_id: str, telemetry_meta: dict = None) -> float:
        if self.mode == "BASELINE_EQUAL_WEIGHT" or not telemetry_meta:
            return 1.0
        qc_score = telemetry_meta.get("qc_score", 1.0)
        gap_ratio = telemetry_meta.get("gap_ratio", 0.0)
        noise_rms = telemetry_meta.get("noise_rms", 1.0)
        q_completeness = max(0.0, 1.0 - gap_ratio)
        q_noise = 1.0 if noise_rms <= 2.5 else max(0.2, 2.5 / noise_rms)
        q_qc = max(0.0, min(1.0, float(qc_score)))
        return float(q_completeness * q_noise * q_qc)
