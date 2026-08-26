#!/usr/bin/env python3
"""Sweep Temperature T locally using raw logits from V8+TS6.3 run."""
import csv, json, numpy as np

rows = list(csv.DictReader(open(r"D:\opt\pimes\EWS_Deployment_V8\prediction_v8_ts63.csv")))
N = len(rows)
print(f"Samples: {N}")

# Compute probabilities for various T values from raw logits
# sigmoid(x/T) = softmax([0, x/T])[1] = exp(x/T) / (1 + exp(x/T))
# But we need softmax([logit0/T, logit1/T]) for class 1
logit0 = np.array([float(r["raw_logit_class0"]) for r in rows])
logit1 = np.array([float(r["raw_logit_class1"]) for r in rows])

results = {}
print(f"\n{'T':>5} {'Min':>8} {'Max':>8} {'Mean':>8} {'Median':>8} {'POS(.5)':>9} {'%':>6} {'FPR':>6}")
print("-" * 60)

for T in [3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 5.7, 5.8, 5.9, 6.0, 6.1, 6.2, 6.3, 6.5, 7.0, 8.0, 10.0]:
    e0 = np.exp(logit0 / T)
    e1 = np.exp(logit1 / T)
    p1 = e1 / (e0 + e1)
    
    above_50 = int(np.sum(p1 >= 0.50))
    above_30 = int(np.sum(p1 >= 0.30))
    above_70 = int(np.sum(p1 >= 0.70))
    pct = above_50 / N * 100
    
    results[str(T)] = {
        "T": T,
        "min_p": round(float(p1.min()), 4),
        "max_p": round(float(p1.max()), 4),
        "mean_p": round(float(p1.mean()), 4),
        "median_p": round(float(np.median(p1)), 4),
        "positive_0.50": above_50,
        "positive_pct": round(pct, 1),
        "above_0.30": above_30,
        "above_0.70": above_70,
    }
    
    print(f"{T:>5.1f} {p1.min():>8.4f} {p1.max():>8.4f} {p1.mean():>8.4f} {np.median(p1):>8.4f} {above_50:>9} {pct:>5.1f}% {above_70:>5}")

with open(r"D:\opt\pimes\EWS_Deployment_V8\temperature_sweep_local.json", "w") as f:
    json.dump(results, f, indent=2)

print("\n=== Interpretation ===")
print("T=6.3: Original calibration. Max=0.495, all below threshold.")
print("T=5.0: Aggressive. 87% positive (too many false positives).")
print("Look for T where POS transitions from 0 to moderate (10-30%).")
print("That T = natural decision boundary of the model.")
