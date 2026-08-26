#!/usr/bin/env python3
"""CLEAN V8 inference — build model directly, load checkpoint with key remap."""
import os, sys, csv, time
from pathlib import Path
import numpy as np
import torch
import torch.nn.functional as F
import h5py

ROOT = Path("/opt/pimes")
sys.path.insert(0, str(ROOT / "laws" / "ScalogramV3_V8_Repository" / "model"))
from V3_Model_v8 import MultiTaskScalogramV3_v8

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

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=str, default=str(ROOT / "laws" / "h5"))
    parser.add_argument("--output", type=str, default=str(ROOT / "EWS_Deployment_V8" / "prediction_v8_clean.csv"))
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--T", type=float, default=6.3)
    parser.add_argument("--device", type=str, default="cpu")
    args = parser.parse_args()

    print(f"=== CLEAN V8 MultiTaskScalogramV3_v8 + T={args.T} ===")
    
    # Build model from source
    model = MultiTaskScalogramV3_v8(pretrained=False)
    model.eval()
    
    # Load checkpoint with key remapping
    ckpt_path = ROOT / "laws" / "checkpoints" / "v8_supcon_best.pth"
    ckpt = torch.load(str(ckpt_path), map_location=args.device, weights_only=False)
    sd = ckpt['model_state_dict'] if isinstance(ckpt, dict) and 'model_state_dict' in ckpt else ckpt
    
    remapped = {}
    for k, v in sd.items():
        remapped[KEY_REMAP.get(k, k)] = v
    
    missing, unexpected = model.load_state_dict(remapped, strict=False)
    model.to(args.device)
    
    print(f"Parameters: {sum(p.numel() for p in model.parameters()):,}")
    print(f"GNN keys remapped: 9 keys")
    print(f"Strict load: missing={len(missing)}, unexpected={len(unexpected)}")
    if missing:
        print(f"  Missing: {missing}")
    assert len(missing) == 0, "GNN keys NOT loading!"
    
    print(f"\nProcessing H5 files...")
    files = sorted(Path(args.input).glob("*.h5"))
    print(f"Samples: {len(files)}")
    
    results = []
    t0 = time.time()
    
    for i, fpath in enumerate(files):
        try:
            name = fpath.stem; parts = name.split("_")
            date_str = parts[2] if len(parts) >= 3 else "unknown"
            station = parts[1] if len(parts) >= 3 else "unknown"
            
            with h5py.File(str(fpath), 'r') as f:
                daily = f['daily']; grp_station = list(daily.keys())[0]
                grp = daily[grp_station]
                tensor = np.array(grp['tensors'][0], dtype=np.float32)
                cosmic = np.array(grp['cosmic_features'][0], dtype=np.float32)
            
            x_img = torch.from_numpy(tensor).unsqueeze(0).to(args.device)
            x_cosmic = torch.from_numpy(cosmic).unsqueeze(0).to(args.device)
            
            with torch.no_grad():
                out_det, _, _, _, _, _, _ = model(x_img, x_cosmic, T=args.T)
            
            det_probs = F.softmax(out_det, dim=1)
            p_event = det_probs[0, 1].item()
            binary = 1 if p_event >= args.threshold else 0
            
            results.append({
                "date": date_str, "station": station,
                "detection_prob": round(p_event, 6),
                "detection_class": binary,
                "binary": "POSITIVE" if binary else "NEGATIVE",
                "raw_logit_class0": round(out_det[0, 0].item(), 6),
                "raw_logit_class1": round(out_det[0, 1].item(), 6),
            })
            
            if (i+1) % 50 == 0:
                print(f"  [{i+1}/{len(files)}] {time.time()-t0:.0f}s")
                
        except Exception as e:
            print(f"  [ERROR] {fpath.name}: {e}")
            import traceback; traceback.print_exc()
    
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
    for th in [0.99, 0.95, 0.90, 0.80, 0.70, 0.60, 0.50]:
        cnt = sum(1 for p in probs if p >= th)
        print(f">= {th:.2f}: {cnt:>4} ({cnt/len(probs)*100:.1f}%)")
    
    with open(args.output, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["date","station","detection_prob","detection_class","binary","raw_logit_class0","raw_logit_class1"])
        w.writeheader()
        w.writerows(results)
    print(f"\nSaved: {args.output}")

if __name__ == "__main__":
    main()
