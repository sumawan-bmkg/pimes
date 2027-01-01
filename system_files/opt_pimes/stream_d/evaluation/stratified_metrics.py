# -*- coding: utf-8 -*-
"""
PIMES V9.5-R Stream D: Stratified Evaluation Metrics
Computes stratified evaluation metrics (POD, FAR, CSI, Precision, Recall, Brier score)
only when mathematically valid and sample size > 0.
"""
import math
from typing import Dict, Any, List

def compute_binary_metrics(tp: int, fp: int, fn: int, tn: int) -> Dict[str, Any]:
    """Calculates contingency metrics safely without division by zero."""
    pod = (tp / (tp + fn)) if (tp + fn) > 0 else "NOT ESTIMABLE (N=0)"
    far = (fp / (tp + fp)) if (tp + fp) > 0 else "NOT ESTIMABLE (N=0)"
    csi = (tp / (tp + fp + fn)) if (tp + fp + fn) > 0 else "NOT ESTIMABLE (N=0)"
    precision = (tp / (tp + fp)) if (tp + fp) > 0 else "NOT ESTIMABLE (N=0)"
    recall = pod
    return {
        "TP": tp, "FP": fp, "FN": fn, "TN": tn,
        "POD": pod, "FAR": far, "CSI": csi,
        "Precision": precision, "Recall": recall
    }

def compute_brier_score(forecast_probs: List[float], outcomes: List[int]) -> Any:
    """Computes Brier Score: (1/N) * sum((p_i - y_i)^2)"""
    if not forecast_probs or len(forecast_probs) != len(outcomes):
        return "NOT ESTIMABLE (N=0)"
    n = len(forecast_probs)
    sq_err = sum((p - y) ** 2 for p, y in zip(forecast_probs, outcomes))
    return round(sq_err / n, 6)
