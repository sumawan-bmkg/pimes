"""Scientific Score — 14-component weighted composite score."""
from config import ACCEPTANCE

# ── Component Weights ────────────────────────────────────
WEIGHTS = {
    "reader": 0.10,
    "validation": 0.10,
    "pc3": 0.10,
    "tensor": 0.10,
    "inference": 0.10,
    "prediction": 0.10,
    "fusion": 0.08,
    "alert": 0.07,
    "reproducibility": 0.05,
    "performance": 0.05,
    "collector": 0.05,
    "shadow": 0.05,
    "operational": 0.03,
    "evidence": 0.02,
}
assert abs(sum(WEIGHTS.values()) - 1.0) < 0.001

def score_component(name: str, pass_count: int, total_count: int) -> float:
    """Score for a single component (0-100)."""
    if total_count == 0: return 0.0
    return (pass_count / total_count) * 100.0

def score_composite(component_scores: dict) -> dict:
    """Calculate weighted composite score."""
    weighted_sum = 0.0
    max_weight = 0.0
    details = {}
    for comp, weight in WEIGHTS.items():
        score = component_scores.get(comp, 0)
        weighted = score * weight
        weighted_sum += weighted
        max_weight += weight * 100
        details[comp] = {
            "weight": weight,
            "score": score,
            "weighted": weighted,
        }
    overall = weighted_sum / max_weight * 100 if max_weight > 0 else 0
    return {
        "overall": overall,
        "details": details,
        "pass": overall >= 99.9,
        "verdict": "PASS" if overall >= 99.9 else "FAIL",
    }

def evaluate_equivalence(eq_results: dict) -> dict:
    """Convert per-stage comparison results into component scores."""
    stages = [
        ("reader", "raw", "bit_identical"),
        ("validation", "validation", "bit_identical"),
        ("pc3", "pc3", "bit_identical"),
        ("tensor", "tensor_rmse", ACCEPTANCE["tensor_rmse"]),
        ("inference", "prediction", ACCEPTANCE["prediction_prob_diff"]),
        ("prediction", "prediction", ACCEPTANCE["prediction_prob_diff"]),
        ("fusion", "fusion", "identical"),
        ("alert", "alert", "identical"),
    ]
    scores = {}
    for comp, key, threshold in stages:
        result = eq_results.get(key, {})
        if threshold == "bit_identical":
            passed = result.get("bit_identical", False)
        elif threshold == "identical":
            passed = result.get("identical", False)
        else:
            passed = result.get("rmse", 999) < threshold if isinstance(threshold, float) else False
        scores[comp] = 100.0 if passed else 0.0
    
    scores["reproducibility"] = 100.0 if eq_results.get("reproducibility_score", 0) > 90 else 0.0
    scores["performance"] = 100.0 if eq_results.get("performance_score", 0) > 80 else 0.0
    scores["collector"] = eq_results.get("collector_score", 50)
    scores["shadow"] = eq_results.get("shadow_score", 0)
    scores["operational"] = eq_results.get("operational_score", 0)
    scores["evidence"] = eq_results.get("evidence_score", 0)
    
    return score_composite(scores)
