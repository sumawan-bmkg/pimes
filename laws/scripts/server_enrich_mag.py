#!/usr/bin/env python3
"""
server_enrich_mag.py — Run on server to add magnitude to blindtest CSV
=====================================================================
Reads each H5 file referenced by the predictions CSV, extracts label_mag,
runs frozen V9.5 forward to get pred_mag, and exports enriched CSV.

Usage:
    python server_enrich_mag.py --csv /opt/pimes/laws/artifacts/blindtest_2026_opta_fixed/predictions_2026_opta.csv \
                                --h5-dir /opt/pimes/laws/h5 \
                                --output /opt/pimes/laws/artifacts/blindtest_2026_opta_fixed/predictions_2026_mag_enriched.csv
"""

import argparse
import json
import sys
import time
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
import torch

LAWS_ROOT = Path("/opt/pimes/laws")
V95_CKPT = LAWS_ROOT / "checkpoints" / "optA" / "best_epoch24.pt"
MODEL_PY = LAWS_ROOT / "Bayesian" / "V9_5_Bayesian_Model.py"
PRIORS_DIR = LAWS_ROOT / "priors" / "priors"

STATION_CODES = [
    "ALR", "AMB", "CLP", "GSI", "GTO", "JYP", "KPY", "LPS", "LUT",
    "LWA", "LWK", "MLB", "PLU", "SBG", "SCN", "SKB", "SMI", "SRG",
    "SRO", "TND", "TNT", "TRD", "TRT", "YOG",
]
STATION_TO_IDX = {s: i % 23 for i, s in enumerate(STATION_CODES)}


def load_prior(station: str) -> np.ndarray:
    p = PRIORS_DIR / f"prior_{station}.pt"
    if p.exists():
        arr = np.asarray(torch.load(str(p), map_location="cpu", weights_only=True),
                         dtype=np.float32).flatten()
        if arr.size == 360:
            return arr
    return np.ones(360, dtype=np.float32) / 360.0


def build_model(device: str = "cpu"):
    import importlib.util
    spec = importlib.util.spec_from_file_location("V9_5_Bayesian_Model", str(MODEL_PY))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ModelClass = mod.MultiTaskScalogramV9_5_Bayesian

    model = ModelClass(prior_dim=360, img_feat_dim=512, num_stations=23)
    state = torch.load(str(V95_CKPT), map_location=device, weights_only=True)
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
    print(f"  Model loaded: {len(missing)} missing, {len(unexpected)} unexpected keys")

    for p in model.parameters():
        p.requires_grad = False
    model.eval()
    return model


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True, help="Path to predictions CSV")
    parser.add_argument("--h5-dir", default="/opt/pimes/laws/h5", help="Directory with H5 files")
    parser.add_argument("--output", required=True, help="Output enriched CSV path")
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args()

    print("=" * 60)
    print("  Server Magnitude Enrichment Script")
    print("=" * 60)

    # 1. Load CSV
    df = pd.read_csv(args.csv)
    print(f"\n[1] Loaded {len(df)} rows from {args.csv}")

    # 2. Scan H5 for label_mag
    print("\n[2] Scanning H5 files for label_mag...")
    h5_dir = Path(args.h5_dir)
    mag_labels = {}
    h5_missing = []
    for _, row in df.iterrows():
        fname = row["filename"]
        if fname in mag_labels:
            continue
        fpath = h5_dir / fname
        if not fpath.exists():
            h5_missing.append(fname)
            continue
        try:
            with h5py.File(str(fpath), "r") as f:
                daily = f.get("daily")
                if daily is None:
                    continue
                station = row["station"]
                grp = daily.get(station)
                if grp is None:
                    continue
                if "label_mag" in grp:
                    mag_val = int(np.array(grp["label_mag"]).flatten()[0])
                    mag_labels[fname] = mag_val
        except Exception as e:
            print(f"  WARN: {fname}: {e}")

    print(f"  label_mag found in {len(mag_labels)}/{len(df)} files ({len(h5_missing)} H5 not found)")

    df["gt_mag"] = df["filename"].map(mag_labels)

    # 3. Load model
    print("\n[3] Loading frozen V9.5 model...")
    model = build_model(args.device)
    print(f"  Device: {args.device}")

    # 4. Run inference for magnitude
    print("\n[4] Running magnitude inference...")
    pred_mags = np.full(len(df), np.nan, dtype=np.float32)
    all_indices = df.index.tolist()

    t0 = time.perf_counter()
    batch_size = args.batch_size
    with torch.no_grad():
        for i in range(0, len(df), batch_size):
            chunk_indices = all_indices[i : i + batch_size]
            imgs, cosmics, priors, stns = [], [], [], []
            valid_mask = []

            for idx in chunk_indices:
                row = df.loc[idx]
                fname = row["filename"]
                fpath = h5_dir / fname
                valid = False
                if fpath.exists():
                    try:
                        with h5py.File(str(fpath), "r") as f:
                            daily = f.get("daily")
                            station = row["station"]
                            grp = daily.get(station) if daily else None
                            if grp is not None and "tensors" in grp:
                                img = np.array(grp["tensors"], dtype=np.float32)
                                cosmic = np.array(grp["cosmic_features"], dtype=np.float32)
                                if img.ndim == 4:
                                    img = img[0]
                                if cosmic.ndim == 2:
                                    cosmic = cosmic[0]
                                imgs.append(img)
                                cosmics.append(cosmic)
                                priors.append(load_prior(station))
                                stns.append(STATION_TO_IDX.get(station, 0))
                                valid = True
                    except Exception:
                        pass
                valid_mask.append(valid)

            if not any(valid_mask):
                continue

            x_img = torch.from_numpy(np.stack(imgs)).to(args.device)
            x_cos = torch.from_numpy(np.stack(cosmics)).to(args.device)
            x_pri = torch.from_numpy(np.stack(priors)).to(args.device)
            x_stn = torch.tensor(stns, dtype=torch.long, device=args.device)

            _, out_mag, _, _ = model(x_img, x_cos, x_pri, x_stn)
            mag_np = out_mag.detach().cpu().numpy().flatten()

            write_idx = 0
            for j, valid in enumerate(valid_mask):
                if valid:
                    orig_idx = chunk_indices[j]
                    pred_mags[orig_idx] = mag_np[write_idx]
                    write_idx += 1

            done = min(i + batch_size, len(df))
            if (i // batch_size) % 20 == 0:
                print(f"  Inference: {done}/{len(df)} ({time.perf_counter()-t0:.1f}s)")

    elapsed = time.perf_counter() - t0
    print(f"  Inference complete: {elapsed:.1f}s for {len(df)} samples")

    # 5. Compute circular azimuth error too (for consistency check)
    true_azm = df["true_azm"].to_numpy()
    pred_azm = df["pred_azm"].to_numpy()
    circ_err = np.minimum(np.abs(true_azm - pred_azm), 360 - np.abs(true_azm - pred_azm))
    df["circular_azm_err"] = np.round(circ_err, 2)

    # 6. Export enriched CSV
    df["pred_mag"] = pred_mags
    df.to_csv(args.output, index=False)
    n_with_gt = int(df["gt_mag"].notna().sum())
    n_with_pred = int(df["pred_mag"].notna().sum())
    print(f"\n[5] Exported: {args.output}")
    print(f"  gt_mag non-null: {n_with_gt}/{len(df)}")
    print(f"  pred_mag non-null: {n_with_pred}/{len(df)}")

    # 7. Quick magnitude stats
    both = df[df["gt_mag"].notna() & df["pred_mag"].notna()]
    if len(both) > 0:
        gt = both["gt_mag"].to_numpy().astype(float)
        pr = both["pred_mag"].to_numpy()
        mae = float(np.mean(np.abs(gt - pr)))
        rmse = float(np.sqrt(np.mean((gt - pr) ** 2)))
        print(f"\n[6] Magnitude stats (N={len(both)}):")
        print(f"  MAE  = {mae:.4f}")
        print(f"  RMSE = {rmse:.4f}")
        print(f"  GT range: [{gt.min():.0f}, {gt.max():.0f}]")
        print(f"  Pred range: [{pr.min():.2f}, {pr.max():.2f}]")

        # class breakdown
        for mag_class, label in [(0, "<5.0"), (5, "5.0-5.5"), (6, ">=5.5")]:
            if mag_class == 0:
                mask = gt < 5
            elif mag_class == 5:
                mask = (gt >= 5) & (gt < 6)
            else:
                mask = gt >= 6
            if mask.sum() > 0:
                print(f"  {label}: N={mask.sum()}, MAE={np.mean(np.abs(gt[mask]-pr[mask])):.4f}")

    # 8. Export magnitude-only JSON
    mag_summary = {
        "n_with_gt_mag": n_with_gt,
        "n_with_pred_mag": n_with_pred,
        "n_total": len(df),
    }
    if len(both) > 0:
        mag_summary["mae"] = round(mae, 4)
        mag_summary["rmse"] = round(rmse, 4)
    print(f"\n  Summary: {json.dumps(mag_summary)}")
    print("\n" + "=" * 60)
    print("  DONE")
    print("=" * 60)


if __name__ == "__main__":
    main()
