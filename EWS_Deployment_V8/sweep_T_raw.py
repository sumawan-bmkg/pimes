#!/usr/bin/env python3
"""Sweep T from raw logits (back-calculated from T=6.3 scaled logits)."""
import csv, json, numpy as np

rows = list(csv.DictReader(open(r"D:\opt\pimes\EWS_Deployment_V8\prediction_v8_ts63.csv")))
N = len(rows)
T_FILE = 6.3  # Temperature used when CSV was generated

# Back-calculate raw logits
raw_logit0 = np.array([float(r["raw_logit_class0"]) for r in rows]) * T_FILE
raw_logit1 = np.array([float(r["raw_logit_class1"]) for r in rows]) * T_FILE

print(f"Samples: {N}")
print(f"Raw logit range: [{raw_logit1.min():.4f}, {raw_logit1.max():.4f}]")
print(f"Raw logit mean: {raw_logit1.mean():.4f}")
print(f"P(event) at T=1.0 (no scaling): via softmax")
e0 = np.exp(raw_logit0 / 1.0)
e1 = np.exp(raw_logit1 / 1.0)
p1 = e1 / (e0 + e1)
print(f"  min={p1.min():.6f} max={p1.max():.6f} mean={p1.mean():.6f}")
print(f"  >=0.50: {int(np.sum(p1>=0.50))} >=0.70: {int(np.sum(p1>=0.70))} >=0.90: {int(np.sum(p1>=0.90))}")
print(f"  At T=1.0, softmax probabilities = nearly all 0 or 1")
print(f"  because raw logits are large (~0.5-3.2) and softmax amplifies")

results = {}
header = f"{'T':>5} {'Min':>8} {'Max':>8} {'Mean':>8} {'Median':>8} {'POS(.5)':>9} {'%':>6} {'>=.70':>5} {'>=.90':>5}"
print(f"\n{header}")
print("-" * 65)

for T in [0.5, 0.8, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 5.7, 5.8, 5.9, 6.0, 6.1, 6.2, 6.3, 6.5, 7.0, 8.0, 10.0]:
    e0 = np.exp(raw_logit0 / T)
    e1 = np.exp(raw_logit1 / T)
    p1 = e1 / (e0 + e1)
    
    above_50 = int(np.sum(p1 >= 0.50))
    above_70 = int(np.sum(p1 >= 0.70))
    above_90 = int(np.sum(p1 >= 0.90))
    pct = above_50 / N * 100
    
    results[str(T)] = {
        "T": T,
        "min_p": round(float(p1.min()), 6),
        "max_p": round(float(p1.max()), 6),
        "mean_p": round(float(p1.mean()), 6),
        "median_p": round(float(np.median(p1)), 6),
        "positive_0.50": above_50,
        "positive_pct": round(pct, 1),
        "above_0.70": above_70,
        "above_0.90": above_90,
    }
    print(f"{T:>5.1f} {p1.min():>8.4f} {p1.max():>8.4f} {p1.mean():>8.4f} {np.median(p1):>8.4f} {above_50:>9} {pct:>5.1f}% {above_70:>5} {above_90:>5}")

with open(r"D:\opt\pimes\EWS_Deployment_V8\temperature_sweep_local.json", "w") as f:
    json.dump(results, f, indent=2)

print(f"\n=== Verifikasi ===")
print(f"T=6.3: Max P={results['6.3']['max_p']} (harus ~0.495)")
print(f"T=5.0: Max P={results['5.0']['max_p']} POS={results['5.0']['positive_0.50']} (harus ~495)")
print(f"Jika match dengan server run, back-calc valid!")

# Also print the key insight
print(f"\n=== Model Behavior ===")
print(f"Raw logits mean: class0={raw_logit0.mean():.4f} class1={raw_logit1.mean():.4f}")
print(f"Logit difference mean: {(raw_logit1 - raw_logit0).mean():.4f}")
print(f"Model barely discriminates between classes (< 0 bias difference)")
print(f"At T=6.3, logits ~0.02-0.5, so softmax ~0.47-0.50")
print(f"At T=5.0, logits ~0.03-0.6, some cross 0.50")
