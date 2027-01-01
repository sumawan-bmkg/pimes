"""Statistical equivalence tests. RMSE, MAE, Pearson, Spearman, etc."""
import math, json, numpy as np
from scipy import stats as sp_stats

def rmse(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.sqrt(np.mean((a - b) ** 2)))

def mae(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.mean(np.abs(a - b)))

def mse(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.mean((a - b) ** 2))

def max_abs_error(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.max(np.abs(a - b)))

def mean_diff(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.mean(a - b))

def std_diff(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.std(a - b))

def pearson(a: np.ndarray, b: np.ndarray) -> float:
    if a.std() == 0 or b.std() == 0: return 0.0
    r, _ = sp_stats.pearsonr(a.flatten(), b.flatten())
    return float(r)

def spearman(a: np.ndarray, b: np.ndarray) -> float:
    r, _ = sp_stats.spearmanr(a.flatten(), b.flatten())
    return float(r)

def kendall(a: np.ndarray, b: np.ndarray) -> float:
    r, _ = sp_stats.kendalltau(a.flatten(), b.flatten())
    return float(r)

def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    a_f = a.flatten().astype(np.float64)
    b_f = b.flatten().astype(np.float64)
    dot = np.dot(a_f, b_f)
    norm = np.linalg.norm(a_f) * np.linalg.norm(b_f)
    return float(dot / norm) if norm > 0 else 1.0

def paired_ttest(a: np.ndarray, b: np.ndarray) -> dict:
    t, p = sp_stats.ttest_rel(a.flatten(), b.flatten())
    return {"statistic": float(t), "p_value": float(p)}

def wilcoxon(a: np.ndarray, b: np.ndarray) -> dict:
    try:
        w, p = sp_stats.wilcoxon(a.flatten(), b.flatten())
        return {"statistic": float(w), "p_value": float(p)}
    except:
        return {"statistic": 0.0, "p_value": 1.0}

def ks_test(a: np.ndarray, b: np.ndarray) -> dict:
    d, p = sp_stats.ks_2samp(a.flatten(), b.flatten())
    return {"statistic": float(d), "p_value": float(p)}

def bootstrap_ci(a: np.ndarray, b: np.ndarray, metric=rmse, n_resamples=1000, ci=0.95):
    """Bootstrap confidence interval for a metric."""
    diffs = []
    n = len(a)
    rng = np.random.default_rng(42)
    for _ in range(n_resamples):
        idx = rng.integers(0, n, n)
        diffs.append(metric(a[idx], b[idx]))
    diffs = np.array(diffs)
    lower = np.percentile(diffs, (1 - ci) / 2 * 100)
    upper = np.percentile(diffs, (1 + ci) / 2 * 100)
    return {"lower": float(lower), "upper": float(upper), "mean": float(np.mean(diffs))}

def compare_stage(a, b, label="stage"):
    """Full comparison of two arrays."""
    results = {
        "stage": label,
        "rmse": rmse(a, b),
        "mae": mae(a, b),
        "mse": mse(a, b),
        "max_abs_error": max_abs_error(a, b),
        "mean_diff": mean_diff(a, b),
        "std_diff": std_diff(a, b),
        "pearson": pearson(a, b),
        "spearman": spearman(a, b),
        "cosine_similarity": cosine_similarity(a, b),
        "bit_identical": bool(np.array_equal(a, b)),
    }
    if np.prod(a.shape) < 10000:
        results["kendall"] = kendall(a, b)
        results["wilcoxon"] = wilcoxon(a, b)
        results["ks_test"] = ks_test(a, b)
    return results

def compare_scalar(a: float, b: float, label: str = "scalar") -> dict:
    return {
        "stage": label,
        "a": a, "b": b,
        "abs_diff": abs(a - b),
        "rel_diff": abs(a - b) / (abs(b) + 1e-30),
        "identical": a == b,
    }

def compare_strings(a: str, b: str, label: str = "string") -> dict:
    return {
        "stage": label,
        "identical": a == b,
        "a_len": len(a), "b_len": len(b),
    }
