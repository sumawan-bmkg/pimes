#!/usr/bin/env python3
"""
local_enrich_mag.py — Run locally to add magnitude predictions + GT to CSV
=========================================================================
Local dataset: D:/multi/scalogramv3/2026/scalogram (2904 H5 files)
Model: checkpoints/optA/best_epoch24.pt (frozen V9.5)
Output: enriched CSV with gt_mag_class, pred_mag_class, pred_mag_probs
"""

import sys
import time
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
import torch

# Paths
LAWS = Path("D:/opt/pimes/laws")
DATA = Path("D:/multi/scalogramv3/2026/scalogram")
CKPT = LAWS / "checkpoints/optA/best_epoch24.pt"
PRIORS = LAWS / "priors/priors"
CSV_IN = LAWS / "artifacts/blindtest_2026_opta_fixed/predictions_2026_opta.csv"
CSV_OUT = LAWS / "artifacts/blindtest_2026_opta_fixed/predictions_2026_mag_enriched.csv"

# MAG_BINS = [0, 4.0, 4.5, 5.0, 5.5, 10.0]
# Class 0: M<4, 1: 4-4.5, 2: 4.5-5, 3: 5-5.5, 4: >=5.5
MAG_CLASS_LABELS = ["M<4.0", "M 4.0-4.5", "M 4.5-5.0", "M 5.0-5.5", "M>=5.5"]
MAG_CLASS_MIDPOINTS = [3.5, 4.25, 4.75, 5.25, 6.0]

STATIONS = [
    "ALR","AMB","CLP","GSI","GTO","JYP","KPY","LPS","LUT",
    "LWA","LWK","MLB","PLU","SBG","SCN","SKB","SMI","SRG",
    "SRO","TND","TNT","TRD","TRT","YOG",
]
STN2IDX = {s: i % 23 for i, s in enumerate(STATIONS)}


def load_prior(station):
    p = PRIORS / f"prior_{station}.pt"
    if p.exists():
        a = np.asarray(torch.load(str(p), map_location="cpu", weights_only=True), dtype=np.float32).flatten()
        if a.size == 360:
            return a
    return np.ones(360, dtype=np.float32) / 360.0


def build_model(device="cpu"):
    import importlib.util
    spec = importlib.util.spec_from_file_location("V95", str(LAWS / "Bayesian/V9_5_Bayesian_Model.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    model = mod.MultiTaskScalogramV9_5_Bayesian(prior_dim=360, img_feat_dim=512, num_stations=23)

    state = torch.load(str(CKPT), map_location=device, weights_only=True)
    sd = state.get("model_state_dict") or state.get("state_dict") or state
    sd_clean = {k.replace("module.", ""): v for k, v in sd.items()}
    remap = {
        "gnn.gat1.a": "gnn.gat1_a", "gnn.gat2.a": "gnn.gat2_a",
        "gnn.gat1.W": "gnn.gat1_W", "gnn.gat2.W": "gnn.gat2_W",
        "gnn.gat1.norm": "gnn.gat1_norm", "gnn.gat2.norm": "gnn.gat2_norm",
        "gnn.consensus.k_sensitivity": "gnn.k_sensitivity",
    }
    sd_final = {}
    for k, v in sd_clean.items():
        nk = k
        for old, new in remap.items():
            nk = nk.replace(old, new)
        sd_final[nk] = v

    missing, unexpected = model.load_state_dict(sd_final, strict=False)
    print(f"  Model loaded: {len(missing)} missing, {len(unexpected)} unexpected")
    for p in model.parameters():
        p.requires_grad = False
    model.eval()
    return model


def main():
    t_start = time.perf_counter()

    # 1. Load CSV
    df = pd.read_csv(str(CSV_IN))
    print(f"[1] CSV loaded: {len(df)} rows")
    print(f"    Columns: {list(df.columns)}")

    # 2. Scan ALL H5 for label_mag
    print(f"\n[2] Scanning H5 in {DATA} for label_mag...")
    t2 = time.perf_counter()
    mag_labels = {}
    h5_exists = {}
    scan_err = 0
    for fname in df["filename"].unique():
        fpath = DATA / fname
        if not fpath.exists():
            h5_exists[fname] = False
            continue
        h5_exists[fname] = True
        try:
            with h5py.File(str(fpath), "r") as f:
                daily = f.get("daily")
                station = df[df["filename"] == fname].iloc[0]["station"]
                grp = daily.get(station) if daily else None
                if grp is not None:
                    if "label_mag" in grp:
                        mag_labels[fname] = int(np.array(grp["label_mag"]).flatten()[0])
                    if "label_event" in grp:
                        pass  # already in CSV
        except Exception as e:
            scan_err += 1

    n_found = sum(1 for f in df["filename"] if f in h5_exists and h5_exists[f])
    n_has_mag = sum(1 for f in df["filename"] if f in mag_labels)
    print(f"    H5 exists: {n_found}/{len(df)} rows ({len(mag_labels)} unique files with label_mag)")
    print(f"    Scan errors: {scan_err}")
    print(f"    Time: {time.perf_counter()-t2:.1f}s")

    # Map gt_mag to CSV
    df["gt_mag_raw"] = df["filename"].map(mag_labels)

    # Map raw magnitude to class index
    def raw_to_class(v):
        if v is None or (isinstance(v, float) and np.isnan(v)):
            return None
        v = int(v)
        if v == 0:
            return 0  # no-event → class 0 (M<4)
        elif v == 3:
            return 0  # M=3.x → class 0 (M<4)
        elif v == 4:
            return 1  # M=4.x → class 1 (M 4-4.5) — but actually 4 could mean various
        elif v == 5:
            return 3  # M=5.x → class 3 (M 5-5.5)
        else:
            return None

    df["gt_mag_class"] = df["gt_mag_raw"].apply(raw_to_class)

    # Print distribution
    print(f"\n    Raw label_mag distribution:")
    for val, cnt in sorted(df["gt_mag_raw"].value_counts().items()):
        if pd.notna(val):
            print(f"      {int(val)}: {cnt} ({cnt/len(df)*100:.1f}%)")

    # 3. Load model
    print(f"\n[3] Loading frozen V9.5...")
    model = build_model()
    print(f"    Device: cpu")

    # 4. Run inference
    print(f"\n[4] Running magnitude inference on {n_found} samples with H5...")
    t4 = time.perf_counter()

    pred_classes = np.full(len(df), -1, dtype=np.int32)
    pred_probs_all = np.full((len(df), 5), np.nan, dtype=np.float32)
    n_inferred = 0
    n_no_h5 = 0

    batch_size = 64
    with torch.no_grad():
        for start in range(0, len(df), batch_size):
            end = min(start + batch_size, len(df))
            chunk = df.iloc[start:end]
            imgs, cosmics, priors_arr, stns = [], [], [], []
            valid_mask = []

            for _, row in chunk.iterrows():
                fname = row["filename"]
                station = row["station"]
                fpath = DATA / fname
                if not fpath.exists() or not h5_exists.get(fname, False):
                    valid_mask.append(False)
                    continue
                try:
                    with h5py.File(str(fpath), "r") as f:
                        daily = f.get("daily")
                        grp = daily.get(station) if daily else None
                        if grp is None or "tensors" not in grp:
                            valid_mask.append(False)
                            continue
                        img = np.array(grp["tensors"], dtype=np.float32)
                        cosmic = np.array(grp["cosmic_features"], dtype=np.float32)
                        if img.ndim == 4:
                            img = img[0]
                        if cosmic.ndim == 2:
                            cosmic = cosmic[0]
                        imgs.append(img)
                        cosmics.append(cosmic)
                        priors_arr.append(load_prior(station))
                        stns.append(STN2IDX.get(station, 0))
                        valid_mask.append(True)
                except Exception:
                    valid_mask.append(False)

            if not any(valid_mask):
                continue

            x_img = torch.from_numpy(np.stack(imgs))
            x_cos = torch.from_numpy(np.stack(cosmics))
            x_pri = torch.from_numpy(np.stack(priors_arr))
            x_stn = torch.tensor(stns, dtype=torch.long)

            _, mag_logits, _, _ = model(x_img, x_cos, x_pri, x_stn)
            mag_probs = torch.softmax(mag_logits, dim=1).numpy()
            mag_preds = np.argmax(mag_probs, axis=1)

            wi = 0
            for j, valid in enumerate(valid_mask):
                if valid:
                    idx = start + j
                    pred_classes[idx] = mag_preds[wi]
                    pred_probs_all[idx] = mag_probs[wi]
                    n_inferred += 1
                    wi += 1

            n_no_h5 += sum(1 for v in valid_mask if not v)

            if (start // batch_size) % 50 == 0:
                print(f"    {min(end, len(df))}/{len(df)} ({time.perf_counter()-t4:.1f}s)")

    print(f"    Inferred: {n_inferred}, No H5: {n_no_h5}")
    print(f"    Time: {time.perf_counter()-t4:.1f}s")

    # 5. Enrich CSV
    df["pred_mag_class"] = pred_classes
    for c in range(5):
        df[f"pred_mag_prob_c{c}"] = pred_probs_all[:, c]

    # 6. Compute metrics (only on samples with valid gt and pred)
    both = df[(df["gt_mag_class"].notna()) & (df["pred_mag_class"] >= 0)].copy()
    both["gt_mag_class"] = both["gt_mag_class"].astype(int)
    both["pred_mag_class"] = both["pred_mag_class"].astype(int)

    # Filter out non-event (gt_mag_raw=0) for fair evaluation
    event_mask = both["gt_mag_raw"] > 0
    both_event = both[event_mask]

    print(f"\n[5] Magnitude Classification Metrics:")
    print(f"    Samples with GT + pred: {len(both)}/{len(df)}")
    print(f"    Event-only (gt_mag>0): {len(both_event)}")

    # Overall accuracy (all labeled)
    if len(both) > 0:
        acc_all = (both["gt_mag_class"] == both["pred_mag_class"]).mean()
        print(f"\n    ALL SAMPLES (N={len(both)}):")
        print(f"    Overall Accuracy: {acc_all:.4f}")

        # Confusion matrix
        cm = np.zeros((5, 5), dtype=int)
        for _, row in both.iterrows():
            cm[row["gt_mag_class"], row["pred_mag_class"]] += 1
        print(f"\n    Confusion Matrix (rows=GT, cols=Pred):")
        header = "         " + "  ".join(f"C{c:2d}" for c in range(5))
        print(header)
        for r in range(5):
            line = f"    C{r:2d}  "
            for c in range(5):
                line += f"{cm[r,c]:4d}"
            print(line)

        # Per-class recall
        print(f"\n    Per-class recall:")
        for c in range(5):
            total = cm[c].sum()
            if total > 0:
                print(f"      {MAG_CLASS_LABELS[c]}: {cm[c,c]}/{total} = {cm[c,c]/total:.4f}")
            else:
                print(f"      {MAG_CLASS_LABELS[c]}: (no samples)")

    # Event-only metrics
    if len(both_event) > 0:
        acc_event = (both_event["gt_mag_class"] == both_event["pred_mag_class"]).mean()
        print(f"\n    EVENT-ONLY (N={len(both_event)}):")
        print(f"    Overall Accuracy: {acc_event:.4f}")

        cm_event = np.zeros((5, 5), dtype=int)
        for _, row in both_event.iterrows():
            cm_event[row["gt_mag_class"], row["pred_mag_class"]] += 1
        print(f"\n    Confusion Matrix:")
        header = "         " + "  ".join(f"C{c:2d}" for c in range(5))
        print(header)
        for r in range(5):
            line = f"    C{r:2d}  "
            for c in range(5):
                line += f"{cm_event[r,c]:4d}"
            print(line)

        for c in range(5):
            total = cm_event[c].sum()
            if total > 0:
                print(f"      {MAG_CLASS_LABELS[c]}: {cm_event[c,c]}/{total} = {cm_event[c,c]/total:.4f}")

    # Regression-style MAE using midpoints
    if len(both_event) > 0:
        gt_mid = both_event["gt_mag_class"].map(lambda x: MAG_CLASS_MIDPOINTS[x]).to_numpy()
        pred_mid = both_event["pred_mag_class"].map(lambda x: MAG_CLASS_MIDPOINTS[x]).to_numpy()
        mae_mid = float(np.mean(np.abs(gt_mid - pred_mid)))
        rmse_mid = float(np.sqrt(np.mean((gt_mid - pred_mid) ** 2)))
        print(f"\n    Regression proxy (midpoints):")
        print(f"    MAE  = {mae_mid:.4f} mag units")
        print(f"    RMSE = {rmse_mid:.4f} mag units")

    # 7. Export
    df.to_csv(str(CSV_OUT), index=False)
    print(f"\n[6] Exported: {CSV_OUT}")
    print(f"    Size: {CSV_OUT.stat().st_size} bytes")

    # 8. Summary JSON
    import json
    summary = {
        "n_total": len(df),
        "n_with_h5": n_found,
        "n_inferred": n_inferred,
        "n_with_gt_mag": int(df["gt_mag_raw"].notna().sum()),
        "n_event_with_mag": int(event_mask.sum()) if len(both) > 0 else 0,
        "accuracy_all": float(acc_all) if len(both) > 0 else None,
        "accuracy_event_only": float(acc_event) if len(both_event) > 0 else None,
        "mag_class_distribution_gt": {str(k): int(v) for k, v in df["gt_mag_raw"].value_counts().items() if pd.notna(k)},
    }
    if len(both_event) > 0:
        summary["mae_midpoint"] = round(mae_mid, 4)
        summary["rmse_midpoint"] = round(rmse_mid, 4)
        summary["confusion_matrix_event"] = cm_event.tolist()
        summary["per_class_labels"] = MAG_CLASS_LABELS
        summary["per_class_midpoints"] = MAG_CLASS_MIDPOINTS

    jp = CSV_OUT.parent / "multitask_mag_metrics_2026.json"
    with open(str(jp), "w") as f:
        json.dump(summary, f, indent=2)
    print(f"    JSON: {jp}")

    elapsed = time.perf_counter() - t_start
    print(f"\n{'='*60}")
    print(f"  DONE — Total time: {elapsed:.1f}s")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
