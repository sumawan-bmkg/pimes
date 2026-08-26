#!/usr/bin/env python3
"""V8 SupCon Inference with Temperature Scaling T=6.3 — Correct Architecture.
Uses the real MultiTaskScalogramV3_v8 model (EfficientNet + GNN + BiGRU + heads).
"""
import os, sys, csv, time, json
from pathlib import Path
import numpy as np
import torch
import torch.nn.functional as F
import h5py

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ScalogramV3_V8_Repository" / "model"))
sys.path.insert(0, str(ROOT / "laws"))
# Also try direct server paths
sys.path.insert(0, "/opt/pimes/laws/ScalogramV3_V8_Repository/model")
sys.path.insert(0, "/opt/pimes/laws")
sys.path.insert(0, str(ROOT / "laws"))
# Also try direct server paths
sys.path.insert(0, "/opt/pimes/laws/ScalogramV3_V8_Repository/model")
sys.path.insert(0, "/opt/pimes/laws")
sys.path.insert(0, str(ROOT / "laws"))
# Also try direct server paths
sys.path.insert(0, "/opt/pimes/laws/ScalogramV3_V8_Repository/model")
sys.path.insert(0, "/opt/pimes/laws")
sys.path.insert(0, str(ROOT / "laws"))
# Also try direct server paths
sys.path.insert(0, "/opt/pimes/laws/ScalogramV3_V8_Repository/model")
sys.path.insert(0, "/opt/pimes/laws")

from V3_Model_v8 import MultiTaskScalogramV3_v8

TEMPERATURE = 6.3
DEFAULT_THRESHOLD = 0.5

def load_h5_data(h5_path):
    """Load scalogram data from operational H5 format."""
    with h5py.File(str(h5_path), 'r') as f:
        station_key = list(f.keys())[0]
        tensor = np.array(f[station_key]['tensor' if 'tensor' in f[station_key] else list(f[station_key].keys())[0]])
    return tensor, station_key

def preprocess(tensor, target_h=128, target_w=1440):
    """Resize scalogram to match V8 model input (128, 1440)."""
    from scipy.ndimage import zoom
    if tensor.ndim == 2:
        current_h, current_w = tensor.shape
        factors = (target_h / current_h, target_w / current_w)
        tensor = zoom(tensor, factors, order=1)
        tensor = np.stack([tensor] * 3, axis=0)
    elif tensor.ndim == 3:
        if tensor.shape[0] not in (1, 3):
            tensor = np.transpose(tensor, (2, 0, 1))
        if tensor.shape[0] == 1:
            tensor = np.repeat(tensor, 3, axis=0)
        current_h, current_w = tensor.shape[1:]
        factors = (1, target_h / current_h, target_w / current_w)
        tensor = zoom(tensor, factors, order=1)
    tensor = tensor.astype(np.float32)
    if tensor.max() > 1.0:
        tensor = tensor / 255.0
    return tensor

def extract_date_station(h5_path):
    name = Path(h5_path).stem  # scalogram_ALR_20260101
    parts = name.split('_')
    if len(parts) >= 3:
        return parts[2], parts[1]
    return "unknown", "unknown"

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=str, required=True, help="H5 file or folder")
    parser.add_argument("--output", type=str, default="prediction_v8_ts63.csv")
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    parser.add_argument("--T", type=float, default=TEMPERATURE, help="Temperature scaling factor")
    parser.add_argument("--device", type=str, default="cpu")
    args = parser.parse_args()
    
    print(f"Model: MultiTaskScalogramV3_v8 + Temperature T={args.T}")
    print(f"Device: {args.device}")
    
    # Build and load
    model = MultiTaskScalogramV3_v8(pretrained=False)
    # Try multiple locations for checkpoint
    ckpt_paths = [
        ROOT / "laws" / "checkpoints" / "v8_supcon_best.pth",
        Path("/opt/pimes/laws/checkpoints/v8_supcon_best.pth"),
        ROOT / "checkpoints" / "v8_supcon_best.pth",
    ]
    ckpt_path = None
    for p in ckpt_paths:
        if p.exists():
            ckpt_path = p
            break
    if ckpt_path is None:
        print("ERROR: Checkpoint not found at any path!")
        print(f"Tried: {[str(p) for p in ckpt_paths]}")
        sys.exit(1)
    print(f"Loading checkpoint: {ckpt_path}")
    checkpoint = torch.load(str(ckpt_path), map_location=args.device, weights_only=False)
    if isinstance(checkpoint, dict) and 'model_state_dict' in checkpoint:
        checkpoint = checkpoint['model_state_dict']
    
    # Remap GNN keys: dots → underscores
    remap = {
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
    new_sd = {}
    for k, v in checkpoint.items():
        new_sd[remap.get(k, k)] = v
    
    model.load_state_dict(new_sd)
    model.to(args.device)
    model.eval()
    print(f"Model loaded. Parameters: {sum(p.numel() for p in model.parameters()):,}")
    
    # Collect files
    input_path = Path(args.input)
    if input_path.is_dir():
        files = sorted(input_path.glob("*.h5"))
    else:
        files = [input_path]
    print(f"Samples: {len(files)}")
    
    results = []
    t0 = time.time()
    
    for i, fpath in enumerate(files):
        try:
            date_str, station = extract_date_station(str(fpath))
            scalogram, _ = load_h5_data(str(fpath))
            x_img = preprocess(scalogram)  # (3, 128, 1440)
            x_img_t = torch.from_numpy(x_img).unsqueeze(0).to(args.device)  # (1, 3, 128, 1440)
            x_cosmic = torch.zeros(1, 2, device=args.device)  # zero cosmic features
            
            with torch.no_grad():
                out_det, out_mag, out_azm, reg_score, att_w, proj, v_fus = model(x_img_t, x_cosmic, T=args.T)
            
            # Detection: softmax over 2 classes, take class 1 probability
            det_probs = F.softmax(out_det, dim=1)
            p_event = det_probs[0, 1].item()
            
            # Binary decision
            binary = 1 if p_event >= args.threshold else 0
            
            # Magnitude: argmax over 5 bins 
            mag_bin = out_mag.argmax(dim=1).item()
            mag_estimate = [3.0, 4.0, 5.0, 6.0, 7.0][mag_bin] if mag_bin < 5 else 5.0
            
            # Azimuth: from sin/cos
            azm_sin = out_azm[0, 0].item()
            azm_cos = out_azm[0, 1].item()
            azimuth = (np.degrees(np.arctan2(azm_sin, azm_cos)) + 360) % 360
            
            gate_value = reg_score.item() if hasattr(reg_score, 'item') else float(reg_score)
            
            results.append({
                "date": date_str,
                "station": station,
                "detection_prob": round(p_event, 6),
                "detection_class": binary,
                "binary": "POSITIVE" if binary else "NEGATIVE",
                "magnitude": round(mag_estimate, 1),
                "azimuth_deg": round(azimuth, 1),
                "gate_value": round(gate_value, 4),
                "raw_logit_class0": round(out_det[0, 0].item(), 6),
                "raw_logit_class1": round(out_det[0, 1].item(), 6),
            })
            
            if (i+1) % 50 == 0:
                elapsed = time.time() - t0
                print(f"  [{i+1}/{len(files)}] {elapsed:.0f}s avg={elapsed/(i+1):.1f}s/file")
                
        except Exception as e:
            print(f"  [ERROR] {fpath.name}: {e}")
    
    # Stats
    probs = [r["detection_prob"] for r in results]
    classes = [r["detection_class"] for r in results]
    print(f"\n=== RESULTS: {len(results)} samples ===")
    print(f"Min P(event): {min(probs):.6f}")
    print(f"Max P(event): {max(probs):.6f}")
    print(f"Mean: {sum(probs)/len(probs):.6f}")
    print(f"POSITIVE (>= {args.threshold}): {sum(classes)}")
    print(f"NEGATIVE: {len(classes) - sum(classes)}")
    print(f"Above 0.50: {sum(1 for p in probs if p>=0.50)}")
    print(f"Above 0.30: {sum(1 for p in probs if p>=0.30)}")
    print(f"Above 0.10: {sum(1 for p in probs if p>=0.10)}")
    print(f"Above 0.05: {sum(1 for p in probs if p>=0.05)}")
    
    # Save CSV
    with open(args.output, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["date","station","detection_prob","detection_class","binary","magnitude","azimuth_deg","gate_value","raw_logit_class0","raw_logit_class1"])
        w.writeheader()
        w.writerows(results)
    print(f"Saved: {args.output}")
    
    # Comparison with old LAWS V9.5
    old_csv = ROOT / "laws_run_all_20260726_082947" / "prediction.csv"
    if old_csv.exists():
        with open(old_csv) as f:
            old = list(csv.DictReader(f))
        old_probs = sorted([float(r["detection_prob"]) for r in old])
        print(f"\n=== Old LAWS V9.5 vs NEW V8+T={args.T} ===")
        print(f"Old V9.5 max: {max(old_probs):.6f}  New V8+T={args.T} max: {max(probs):.6f}")
        print(f"Old V9.5 mean: {sum(old_probs)/len(old_probs):.6f}  New V8+T={args.T} mean: {sum(probs)/len(probs):.6f}")

if __name__ == "__main__":
    main()
