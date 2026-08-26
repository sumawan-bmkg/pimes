#!/usr/bin/env python3
"""
Script lengkap untuk menjalankan inference dengan model V8 SupCon + Temperature Scaling,
menyimpan hasil ke CSV, dan mengupload ke server untuk Dashboard D + B.

Model: EfficientNet-B1 + Temperature Scaling T=6.3
Weight: v3_v8_conv_fpr_best_weights.pth (= v8_supcon_best.pth, SHA256 same)
"""
import argparse, sys, os, csv, json, time
from pathlib import Path
import numpy as np
import torch
import torch.nn.functional as F
import torchvision.models as models
import h5py

# ---------- KONFIGURASI ----------
TEMPERATURE = 6.3
DEFAULT_THRESHOLD = 0.5
LABELS = {0: "NEGATIVE", 1: "POSITIVE"}

def load_model(weights_path, device="cpu"):
    model = models.efficientnet_b1(pretrained=False)
    num_features = model.classifier[1].in_features
    model.classifier[1] = torch.nn.Linear(num_features, 1)
    checkpoint = torch.load(weights_path, map_location=device, weights_only=False)
    if isinstance(checkpoint, dict) and 'model_state_dict' in checkpoint:
        model.load_state_dict(checkpoint['model_state_dict'])
    else:
        model.load_state_dict(checkpoint)
    model.to(device)
    model.eval()
    return model

def predict(model, input_tensor, threshold=DEFAULT_THRESHOLD):
    model.eval()
    with torch.no_grad():
        raw_logit = model(input_tensor)
        if raw_logit.dim() > 1:
            raw_logit = raw_logit.squeeze()
        raw_logit_val = raw_logit.item()
        # Temperature Scaling
        calibrated_logit = raw_logit_val / TEMPERATURE
        calibrated_prob = 1.0 / (1.0 + np.exp(-calibrated_logit))
        label_int = 1 if calibrated_prob >= threshold else 0
    return {
        "probability": round(calibrated_prob, 6),
        "raw_logit": round(raw_logit_val, 6),
        "label_int": label_int,
        "label": LABELS[label_int],
    }

def preprocess_scalogram(h5_path, target_size=224):
    with h5py.File(h5_path, 'r') as f:
        data_key = list(f.keys())[0]
        scalogram = np.array(f[data_key])
    if scalogram.ndim == 2:
        scalogram = np.stack([scalogram] * 3, axis=0)
    elif scalogram.ndim == 3:
        if scalogram.shape[0] not in (1, 3):
            scalogram = np.transpose(scalogram, (2, 0, 1))
        if scalogram.shape[0] == 1:
            scalogram = np.repeat(scalogram, 3, axis=0)
    scalogram = scalogram.astype(np.float32)
    if scalogram.max() > 1.0:
        scalogram = scalogram / 255.0
    if scalogram.shape[1] != target_size or scalogram.shape[2] != target_size:
        from scipy.ndimage import zoom
        factors = (1, target_size / scalogram.shape[1], target_size / scalogram.shape[2])
        scalogram = zoom(scalogram, factors, order=1)
    tensor = torch.tensor(scalogram, dtype=torch.float32).unsqueeze(0)
    return tensor

def extract_date_and_station(h5_path):
    """Extract date and station from filename: scalogram_STATION_YYYYMMDD.h5"""
    name = Path(h5_path).stem  # scalogram_ALR_20260101
    parts = name.split("_")
    if len(parts) >= 3:
        station = parts[1]
        date_str = parts[2]
        return date_str, station
    return "unknown", "unknown"

def main():
    parser = argparse.ArgumentParser(description="V8 SupCon Inference + Temperature Scaling")
    parser.add_argument("--input", type=str, default=str(Path(__file__).parent.parent / "laws" / "h5"),
                        help="Folder H5 files")
    parser.add_argument("--weights", type=str,
                        default=str(Path(__file__).parent / "v3_v8_conv_fpr_best_weights.pth"),
                        help="Model weights")
    parser.add_argument("--output", type=str, default="prediction_v8_ts6.3.csv",
                        help="Output CSV path")
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    parser.add_argument("--device", type=str, default="cpu")
    args = parser.parse_args()

    input_path = Path(args.input)
    if input_path.is_file():
        files = [input_path]
    else:
        files = sorted(input_path.glob("*.h5"))
    
    print(f"Model: V8 SupCon (EfficientNet-B1) + Temperature Scaling T={TEMPERATURE}")
    print(f"Weights: {args.weights}")
    print(f"Samples: {len(files)}")
    print(f"Device: {args.device}")
    print(f"Threshold: {args.threshold}")
    print()
    
    model = load_model(args.weights, device=args.device)
    
    results = []
    t0 = time.time()
    
    for i, fpath in enumerate(files):
        try:
            date_str, station = extract_date_and_station(str(fpath))
            input_tensor = preprocess_scalogram(str(fpath)).to(args.device)
            result = predict(model, input_tensor, threshold=args.threshold)
            
            results.append({
                "date": date_str,
                "station": station,
                "detection_prob": result["probability"],
                "detection_class": result["label_int"],
                "raw_logit": result["raw_logit"],
                "binary": "POSITIVE" if result["label_int"] == 1 else "NEGATIVE",
            })
            
            if (i+1) % 50 == 0:
                elapsed = time.time() - t0
                print(f"  [{i+1}/{len(files)}] {elapsed:.1f}s")
        except Exception as e:
            print(f"  [ERROR] {fpath.name}: {e}")
    
    # Stats
    probs = [r["detection_prob"] for r in results]
    classes = [r["detection_class"] for r in results]
    print(f"\n=== Results: {len(results)} samples ===")
    print(f"Min P(det): {min(probs):.6f}")
    print(f"Max P(det): {max(probs):.6f}")
    print(f"Mean P(det): {sum(probs)/len(probs):.6f}")
    print(f"POSITIVE: {sum(classes)}")
    print(f"NEGATIVE: {len(classes) - sum(classes)}")
    
    above_50 = sum(1 for p in probs if p >= 0.50)
    above_30 = sum(1 for p in probs if p >= 0.30)
    above_10 = sum(1 for p in probs if p >= 0.10)
    above_05 = sum(1 for p in probs if p >= 0.05)
    print(f"Above 0.50: {above_50}")
    print(f"Above 0.30: {above_30}")
    print(f"Above 0.10: {above_10}")
    print(f"Above 0.05: {above_05}")
    
    # Save CSV
    with open(args.output, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["date","station","detection_prob","detection_class","binary","raw_logit"])
        writer.writeheader()
        writer.writerows(results)
    print(f"\nSaved: {args.output} ({len(results)} rows)")
    
    # Also save JSON with full distribution
    hist_data = {
        "model": "V8 SupCon (EfficientNet-B1) + Temperature Scaling T=6.3",
        "weights_hash": "8e6821b9ba254072fe9459442df9f01df0e879b08141a06cf2f3c42e01ed6b52",
        "n_samples": len(results),
        "min_p": min(probs),
        "max_p": max(probs),
        "mean_p": sum(probs)/len(probs),
        "median_p": sorted(probs)[len(probs)//2],
        "n_positive": sum(classes),
        "n_negative": len(classes) - sum(classes),
        "above_0_50": above_50,
        "above_0_30": above_30,
        "above_0_10": above_10,
        "above_0_05": above_05,
        "bins_10": [],
    }
    
    # Compute 10-bin histogram
    bin_edges = [0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95, 1.01]
    bin_counts = [0] * (len(bin_edges)-1)
    for p in probs:
        for bi in range(len(bin_edges)-1):
            if bin_edges[bi] <= p < bin_edges[bi+1]:
                bin_counts[bi] += 1
                break
    hist_data["bins"] = [{"range": f"{bin_edges[i]:.2f}-{bin_edges[i+1]:.2f}", "count": bin_counts[i]} for i in range(len(bin_counts))]
    
    json_path = args.output.replace(".csv", ".json")
    with open(json_path, "w") as f:
        json.dump(hist_data, f, indent=2)
    print(f"Saved: {json_path}")
    
    # Comparison with old results
    old_csv = Path(r"D:\opt\pimes\laws\laws_run_all_20260726_082947\prediction.csv")
    if old_csv.exists():
        with open(old_csv) as f:
            old_rows = list(csv.DictReader(f))
        old_probs = sorted([float(r["detection_prob"]) for r in old_rows])
        print(f"\n=== Comparison: Old LAWS V9.5 vs New V8+TS6.3 ===")
        print(f"Old max P(det): {max(old_probs):.6f}")
        print(f"New max P(det): {max(probs):.6f}")
        print(f"Old mean P(det): {sum(old_probs)/len(old_probs):.6f}")
        print(f"New mean P(det): {sum(probs)/len(probs):.6f}")

if __name__ == "__main__":
    main()
