#!/usr/bin/env python3
"""V8 SupCon + Temperature Scaling T=6.3 — Direct inference.
Uses MultiTaskScalogramV3_v8 with T=6.3 parameter in forward()."""
import os, sys, csv, time
from pathlib import Path
import numpy as np
import torch
import torch.nn.functional as F
import h5py
import warnings
warnings.filterwarnings('ignore')

ROOT = Path("/opt/pimes")
sys.path.insert(0, str(ROOT / "laws"))
sys.path.insert(0, str(ROOT / "laws" / "ScalogramV3_V8_Repository" / "model"))

from app.models.v8_model import V8SupConInference

TEMPERATURE = 6.3
DEFAULT_THRESHOLD = 0.5

def load_h5(h5_path):
    """Load H5 in LAWS format: daily/ALR/tensors + daily/ALR/cosmic_features"""
    with h5py.File(str(h5_path), 'r') as f:
        # Find the first station group under daily/
        daily = f['daily']
        station = list(daily.keys())[0]
        grp = daily[station]
        tensor = np.array(grp['tensors'][0], dtype=np.float32)  # (3, 128, 1440)
        cosmic = np.array(grp['cosmic_features'][0], dtype=np.float32)  # (2,)
    return tensor, cosmic, station

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=str, default=str(ROOT / "laws" / "h5"))
    parser.add_argument("--output", type=str, default=str(ROOT / "EWS_Deployment_V8" / "prediction_v8_ts63.csv"))
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    parser.add_argument("--T", type=float, default=TEMPERATURE)
    parser.add_argument("--device", type=str, default="cpu")
    args = parser.parse_args()

    print(f"Model: V8 SupCon + Temperature Scaling T={args.T}")
    print(f"Threshold: {args.threshold}, Device: {args.device}")
    
    # Load model
    v8inf = V8SupConInference(
        checkpoint_path=str(ROOT / "laws" / "checkpoints" / "v8_supcon_best.pth"),
        device=args.device,
        strict_load=False
    )
    model = v8inf.model  # raw MultiTaskScalogramV3_v8
    model.eval()
    print(f"Model loaded. Parameters: {sum(p.numel() for p in model.parameters()):,}")
    
    # Collect H5 files
    files = sorted(Path(args.input).glob("*.h5"))
    print(f"Samples: {len(files)}")
    
    results = []
    t0 = time.time()
    
    for i, fpath in enumerate(files):
        try:
            name = fpath.stem  # scalogram_ALR_20250101
            parts = name.split("_")
            date_str = parts[2] if len(parts) >= 3 else "unknown"
            station = parts[1] if len(parts) >= 3 else "unknown"
            
            # Load H5 correctly
            tensor, cosmic, _ = load_h5(str(fpath))
            
            # Convert to tensors
            x_img = torch.from_numpy(tensor).unsqueeze(0).to(args.device)   # (1, 3, 128, 1440)
            x_cosmic = torch.from_numpy(cosmic).unsqueeze(0).to(args.device) # (1, 2)
            
            # Forward pass with Temperature Scaling
            with torch.no_grad():
                out_det, out_mag, out_azm, reg_score, att_w, proj, v_fus = model(
                    x_img, x_cosmic, T=args.T
                )
            
            # Detection: softmax over 2 classes → class 1 probability
            det_probs = F.softmax(out_det, dim=1)
            p_event = det_probs[0, 1].item()
            
            # Binary decision
            binary = 1 if p_event >= args.threshold else 0
            
            results.append({
                "date": date_str,
                "station": station,
                "detection_prob": round(p_event, 6),
                "detection_class": binary,
                "binary": "POSITIVE" if binary else "NEGATIVE",
                "raw_logit_class0": round(out_det[0, 0].item(), 6),
                "raw_logit_class1": round(out_det[0, 1].item(), 6),
            })
            
            if (i+1) % 50 == 0:
                elapsed = time.time() - t0
                print(f"  [{i+1}/{len(files)}] {elapsed:.0f}s avg={elapsed/(i+1):.1f}s/sample")
                
        except Exception as e:
            print(f"  [ERROR] {fpath.name}: {e}")
    
    if not results:
        print("No results! Check H5 loading.")
        return
    
    # Stats
    probs = [r["detection_prob"] for r in results]
    classes = [r["detection_class"] for r in results]
    print(f"\n=== RESULTS: {len(results)} samples ===")
    print(f"Min P(event): {min(probs):.6f}")
    print(f"Max P(event): {max(probs):.6f}")
    print(f"Mean: {sum(probs)/len(probs):.6f}")
    print(f"Median: {sorted(probs)[len(probs)//2]:.6f}")
    print(f"POSITIVE (>= {args.threshold}): {sum(classes)}")
    print(f"NEGATIVE: {len(classes) - sum(classes)}")
    print(f">=0.50: {sum(1 for p in probs if p>=0.50)}")
    print(f">=0.30: {sum(1 for p in probs if p>=0.30)}")
    print(f">=0.10: {sum(1 for p in probs if p>=0.10)}")
    print(f">=0.05: {sum(1 for p in probs if p>=0.05)}")
    
    # Save CSV
    with open(args.output, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["date","station","detection_prob","detection_class","binary","raw_logit_class0","raw_logit_class1"])
        w.writeheader()
        w.writerows(results)
    print(f"Saved: {args.output}")

if __name__ == "__main__":
    main()
