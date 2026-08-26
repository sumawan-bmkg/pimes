#!/usr/bin/env python3
"""FIXED V8+TS inference with GNN key remapping.
V8SupConInference uses strict_load=False which SILENTLY drops GNN keys.
GNN runs with RANDOM weights → no discrimination. Fix this."""
import os, sys, csv, time, json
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

# Key remapping: checkpoint uses dots, model uses underscores
KEY_REMAP = {
    'gnn.gat1.a': 'gnn.gat1_a',
    'gnn.gat1.W.weight': 'gnn.gat1_W.weight',
    'gnn.gat1.norm.weight': 'gnn.gat1_norm.weight',
    'gnn.gat1.norm.bias': 'gnn.gat1_norm.bias',
    'gnn.gat2.a': 'gnn.gat2_a',
    'gnn.gat2.W.weight': 'gnn.gat2_W.weight',
    'gnn.gat2.norm.weight': 'gnn.gat2_norm.weight',
    'gnn.gat2.norm.bias': 'gnn.gat2_norm.bias',
    'gnn.consensus.k_sensitivity': 'gnn.k_sensitivity',
}

TEMPERATURE = 6.3
DEFAULT_THRESHOLD = 0.5

def load_h5(h5_path):
    with h5py.File(str(h5_path), 'r') as f:
        daily = f['daily']
        station = list(daily.keys())[0]
        grp = daily[station]
        tensor = np.array(grp['tensors'][0], dtype=np.float32)
        cosmic = np.array(grp['cosmic_features'][0], dtype=np.float32)
    return tensor, cosmic, station

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=str, default=str(ROOT / "laws" / "h5"))
    parser.add_argument("--output", type=str, default=str(ROOT / "EWS_Deployment_V8" / "prediction_v8_fixed.csv"))
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    parser.add_argument("--T", type=float, default=TEMPERATURE)
    parser.add_argument("--device", type=str, default="cpu")
    args = parser.parse_args()

    print(f"=== FIXED V8 SupCon + TS ===")
    print(f"T={args.T}, threshold={args.threshold}, device={args.device}")
    
    # Load V8SupConInference
    v8inf = V8SupConInference(
        checkpoint_path=str(ROOT / "laws" / "checkpoints" / "v8_supcon_best.pth"),
        device=args.device,
        strict_load=False  # This causes the bug!
    )
    model = v8inf.model
    
    # FIX: Re-load checkpoint with key remapping
    ckpt = torch.load(str(ROOT / "laws" / "checkpoints" / "v8_supcon_best.pth"),
                       map_location=args.device, weights_only=False)
    sd = ckpt['model_state_dict'] if isinstance(ckpt, dict) and 'model_state_dict' in ckpt else ckpt
    
    remapped_sd = {}
    for k, v in sd.items():
        remapped_sd[KEY_REMAP.get(k, k)] = v
    
    missing, unexpected = model.load_state_dict(remapped_sd, strict=False)
    print(f"After remap: missing={len(missing)}, unexpected={len(unexpected)}")
    if missing:
        print(f"  STILL MISSING: {missing}")
    if unexpected:
        print(f"  STILL UNEXPECTED: {unexpected}")
    
    model.eval()
    
    # Verify GNN loaded
    gnn_a = model.gnn.gat1_a
    print(f"GNN gat1_a loaded: mean={gnn_a.mean():.4f} std={gnn_a.std():.4f}")
    print(f"Total params: {sum(p.numel() for p in model.parameters()):,}")
    
    files = sorted(Path(args.input).glob("*.h5"))
    print(f"Samples: {len(files)}")
    
    results = []
    t0 = time.time()
    
    for i, fpath in enumerate(files):
        try:
            name = fpath.stem; parts = name.split("_")
            date_str = parts[2] if len(parts) >= 3 else "unknown"
            station = parts[1] if len(parts) >= 3 else "unknown"
            
            tensor, cosmic, _ = load_h5(str(fpath))
            x_img = torch.from_numpy(tensor).unsqueeze(0)
            x_cosmic = torch.from_numpy(cosmic).unsqueeze(0)
            
            with torch.no_grad():
                out_det, out_mag, out_azm, reg_score, att_w, proj, v_fus = model(
                    x_img, x_cosmic, T=args.T
                )
            
            det_probs = F.softmax(out_det, dim=1)
            p_event = det_probs[0, 1].item()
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
                print(f"  [{i+1}/{len(files)}] {elapsed:.0f}s avg={elapsed/(i+1):.1f}s")
                
        except Exception as e:
            print(f"  [ERROR] {fpath.name}: {e}")
    
    if not results:
        print("NO RESULTS!")
        return
    
    probs = [r["detection_prob"] for r in results]
    classes = [r["detection_class"] for r in results]
    print(f"\n=== RESULTS: {len(results)} samples ===")
    print(f"Min P(event): {min(probs):.6f}")
    print(f"Max P(event): {max(probs):.6f}")
    print(f"Mean: {sum(probs)/len(probs):.6f}")
    print(f"Median: {sorted(probs)[len(probs)//2]:.6f}")
    print(f"POSITIVE (>= {args.threshold}): {sum(classes)}")
    print(f"NEGATIVE: {len(classes) - sum(classes)}")
    for th in [0.50, 0.40, 0.30, 0.20, 0.10, 0.05]:
        cnt = sum(1 for p in probs if p >= th)
        print(f">= {th:.2f}: {cnt} ({cnt/len(probs)*100:.1f}%)")
    
    with open(args.output, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["date","station","detection_prob","detection_class","binary","raw_logit_class0","raw_logit_class1"])
        w.writeheader()
        w.writerows(results)
    print(f"\nSaved: {args.output}")

if __name__ == "__main__":
    main()
