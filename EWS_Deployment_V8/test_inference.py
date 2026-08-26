#!/usr/bin/env python3
"""Test inference_ews.py with new Temperature Scaling T=6.3 on batch H5.
Compare P(det) distribution with old LAWS V9.5 results."""
import sys, os, json, subprocess, csv
from pathlib import Path

# Paths
ews_dir = Path(r"D:\opt\pimes\EWS_Deployment_V8")
h5_dir = Path(r"D:\opt\pimes\laws\h5")
inference_script = ews_dir / "inference_ews.py"
weights = ews_dir / "v3_v8_conv_fpr_best_weights.pth"
pred_csv = Path(r"D:\opt\pimes\laws\laws_run_all_20260726_082947\prediction.csv")

# Pick first 20 H5 files for quick comparison
h5_files = sorted(h5_dir.glob("*.h5"))
test_h5 = h5_files[:20]
print(f"Total H5: {len(h5_files)}")
print(f"Test H5 (first 20): {[f.name for f in test_h5]}")

# Run inference_ews.py on first file
print("\n=== Running inference_ews.py on first H5 ===")
result = subprocess.run(
    [sys.executable, str(inference_script), 
     "--input", str(test_h5[0]),
     "--weights", str(weights),
     "--threshold", "0.5"],
    capture_output=True, text=True, timeout=120
)
print(result.stdout[:2000])
print("STDERR:", result.stderr[:500])

# Run batch on all H5 files
print("\n=== Running batch inference on all H5 ===")
result2 = subprocess.run(
    [sys.executable, str(inference_script),
     "--input", str(h5_dir),
     "--weights", str(weights),
     "--threshold", "0.5",
     "--batch"],
    capture_output=True, text=True, timeout=600
)
print(result2.stdout[:5000])
print("STDERR:", result2.stderr[:500])
