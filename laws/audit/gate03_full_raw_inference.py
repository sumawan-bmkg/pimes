"""
GATE 3 — FULL RAW INFERENCE
===========================
Executable replay from real FRG604RC observational files to V9.5 predictions.
No synthetic rows. No metric calculation. One row per successfully processed raw daily file.

Uses multiprocessing with chunking to leverage multiple CPU cores on Windows.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(r"d:\opt\pimes\laws")
PRE = ROOT / "preprocessing_bundle"
AUDIT = ROOT / "audit"
MDATA_PATH = Path(r"D:\multi\missing\mdata2")
CHECKPOINT = ROOT / "checkpoints" / "v95_pimes_optA.pth"
COSMIC_CSV = PRE / "assets" / "cosmic_features_v3.csv"

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PRE))



def import_read_mdata():
    spec = importlib.util.spec_from_file_location("read_mdata", PRE / "data_fetching" / "read_mdata.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod.read_604rcsv_new_python


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_array(a: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def parse_raw_file(path: Path):
    m = re.match(r"S(\d{2})(\d{2})(\d{2})\.([A-Z0-9_]+)(?:\.gz)?$", path.name)
    if not m:
        return None
    yy, mm, dd, stn = m.groups()
    year, month, day = 2000 + int(yy), int(mm), int(dd)
    try:
        dt = datetime(year, month, day)
    except ValueError:
        return None
    return stn, year, month, day, dt.strftime("%Y-%m-%d")


def load_cosmic(path: Path) -> dict[str, tuple[float, float]]:
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df.iloc[:, 0], errors="coerce", utc=True).dt.strftime("%Y-%m-%d")
    kp_col = next((c for c in df.columns if "kp" in c.lower()), None)
    dst_col = next((c for c in df.columns if "dst" in c.lower()), None)
    if not kp_col or not dst_col:
        raise ValueError(f"Kp/Dst columns not found in {path}")
    out = {}
    for _, r in df.dropna(subset=["date"]).iterrows():
        out[str(r["date"])] = (float(r[kp_col]), float(r[dst_col]))
    return out


def iter_files(years: set[int], stations: set[str]):
    from app.utils.prior_loader import STATION_ORDER
    for stn in sorted(stations):
        d = MDATA_PATH / stn
        if not d.exists():
            continue
        for p in sorted(d.glob("S*.gz")) + sorted(x for x in d.glob("S*.*") if not x.name.endswith(".gz")):
            parsed = parse_raw_file(p)
            if not parsed:
                continue
            pstn, year, month, day, date = parsed
            if pstn != stn or year not in years:
                continue
            yield p, stn, year, month, day, date


def worker_process_chunk(chunk_files, checkpoint_sha, model_source_sha, preprocessing_sha, cosmic_dict):
    """
    Worker function executed in subprocess.
    Loads the model once, then processes all assigned files.
    """
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(PRE))

    import torch
    from app.models.v95_model import V95PimesInference
    from app.utils.prior_loader import get_prior_for_station
    from core.polarization import compute_polarization, mad_norm
    from core.signal_processing import GeomagneticSignalProcessor
    from core.tensor_generator import V2TensorGenerator

    read_mdata = import_read_mdata()
    processor = GeomagneticSignalProcessor(sampling_rate=1.0)
    gen = V2TensorGenerator(fs=1.0, wavelet="cmor1.5-1.0")
    model = V95PimesInference(checkpoint_path=CHECKPOINT, device="cpu")

    results = []
    failures = []

    for idx, (path, stn, year, month, day, date) in enumerate(chunk_files):
        try:
            raw = read_mdata(year, month, day, stn, str(MDATA_PATH))
            H, D, Z = raw["H"], raw["D"], raw["Z"]
            
            # Preprocess
            h_pc3, h_mask = processor.bandpass_filter(H)
            d_pc3, d_mask = processor.bandpass_filter(D)
            z_pc3, z_mask = processor.bandpass_filter(Z)
            
            tensor_raw, _ = gen.generate_tensor(h_pc3, d_pc3, z_pc3, apply_pooling=True)
            if tensor_raw.shape != (3, 128, 1440):
                raise ValueError(f"tensor shape {tensor_raw.shape} != (3,128,1440)")
            
            h_cwt = torch.from_numpy(tensor_raw[0]).float()
            z_cwt = torch.from_numpy(tensor_raw[2]).float()
            x_pol = compute_polarization(h_cwt, z_cwt, eps=1e-6, quantile=0.995)
            x_normed = mad_norm(x_pol)
            if not torch.isfinite(x_normed).all():
                raise ValueError("non-finite x_normed")
            
            h_dict = {
                "input_sha": hashlib.sha256(np.ascontiguousarray(np.stack([H, D, Z])).tobytes()).hexdigest(),
                "h_pc3_sha": sha256_array(h_pc3),
                "z_pc3_sha": sha256_array(z_pc3),
                "tensor_sha": sha256_array(tensor_raw),
                "x_normed_sha": sha256_array(x_normed.numpy()),
                "valid_fraction": float((h_mask * d_mask * z_mask).mean()),
                "raw_samples": int(len(H)),
                "nan_count": int(np.isnan(H).sum() + np.isnan(D).sum() + np.isnan(Z).sum()),
            }

            # Cosmic
            kp, dst = cosmic_dict.get(date, (np.nan, np.nan))
            if not np.isfinite(kp) or not np.isfinite(dst):
                raise ValueError(f"missing Kp/Dst for {date}")
            
            x_img = x_normed.unsqueeze(0)
            x_cosmic = torch.tensor([[kp / 9.0, float(np.tanh(dst / 50.0))]], dtype=torch.float32)
            station_id, prior_vec = get_prior_for_station(stn, device="cpu")
            
            res = model.predict(
                x_img,
                x_cosmic,
                torch.tensor([station_id], dtype=torch.long),
                prior_vec.unsqueeze(0),
            )
            
            results.append({
                "timestamp": date + "T00:00:00Z",
                "date": date,
                "station": stn,
                "raw_file": str(path),
                "input_provenance": "FRG604RC",
                "checkpoint_sha": checkpoint_sha,
                "model_source_sha": model_source_sha,
                "preprocessing_sha": preprocessing_sha,
                "kp": kp,
                "dst": dst,
                "storm_state": "storm" if (kp > 4.0 or dst < -30.0) else "quiet",
                "detection_prob": float(res["detection_prob"]),
                "detection_class": int(res["detection_class"]),
                "risk_score": float(res["detection_prob"]),
                "azimuth_deg": float(res["azimuth_deg"]),
                "azimuth_sin": float(res["azimuth_sin"]),
                "azimuth_cos": float(res["azimuth_cos"]),
                "gate_value": float(res["gate_value"]),
                **h_dict,
            })
        except Exception as e:
            failures.append({
                "date": date,
                "station": stn,
                "raw_file": str(path),
                "error": repr(e)
            })
            
    return results, failures


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", default="2018,2019,2020,2021,2022,2023")
    ap.add_argument("--stations", default="")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    from app.utils.prior_loader import STATION_ORDER
    years = {int(x) for x in args.years.split(",") if x.strip()}
    if args.stations:
        stations = {x.strip().upper() for x in args.stations.split(",") if x.strip()}
    else:
        stations = {x.strip().upper() for x in STATION_ORDER if x != "UNK"}

    files = list(iter_files(years, stations))
    if args.limit:
        files = files[: args.limit]

    print(f"Gate 3 total files selected: {len(files)}")
    if len(files) == 0:
        print("No files to process.")
        sys.exit(0)

    AUDIT.mkdir(parents=True, exist_ok=True)
    checkpoint_sha = sha256_file(CHECKPOINT)
    model_source_sha = sha256_file(ROOT / "Bayesian" / "V9_5_Bayesian_Model.py")
    preprocessing_sha = hashlib.sha256(
        (sha256_file(PRE / "core" / "signal_processing.py") + 
         sha256_file(PRE / "core" / "tensor_generator.py") + 
         sha256_file(PRE / "core" / "polarization.py")).encode()
    ).hexdigest()

    cosmic = load_cosmic(COSMIC_CSV)

    # Chunk the files for workers
    num_workers = min(args.workers, len(files))
    chunks = [[] for _ in range(num_workers)]
    for idx, f in enumerate(files):
        chunks[idx % num_workers].append(f)

    print(f"Distributing files across {num_workers} processes...")
    futures = []
    with ProcessPoolExecutor(max_workers=num_workers) as executor:
        for chunk in chunks:
            if not chunk:
                continue
            futures.append(
                executor.submit(
                    worker_process_chunk,
                    chunk,
                    checkpoint_sha,
                    model_source_sha,
                    preprocessing_sha,
                    cosmic,
                )
            )

    all_results = []
    all_failures = []
    for f in futures:
        res, fail = f.result()
        all_results.extend(res)
        all_failures.extend(fail)

    pred_path = AUDIT / "phase3c_raw_inference_predictions.parquet"
    fail_path = AUDIT / "phase3c_gate03_failures.csv"
    summary_path = AUDIT / "phase3c_gate03_summary.json"

    df = pd.DataFrame(all_results)
    if not df.empty:
        # Sort chronologically by date and station
        df = df.sort_values(["date", "station"]).reset_index(drop=True)
        df.to_parquet(pred_path, index=False)
    else:
        # Create empty parquet with correct columns
        pd.DataFrame().to_parquet(pred_path)

    df_fail = pd.DataFrame(all_failures)
    df_fail.to_csv(fail_path, index=False)

    summary = {
        "gate": "GATE_03_FULL_RAW_INFERENCE",
        "years": sorted(years),
        "stations_requested": sorted(stations),
        "files_selected": len(files),
        "rows_written": int(len(df)),
        "failures": int(len(df_fail)),
        "output": str(pred_path),
        "failures_csv": str(fail_path),
        "checkpoint_sha": checkpoint_sha,
        "model_source_sha": model_source_sha,
        "preprocessing_sha": preprocessing_sha,
        "result": "PASS" if len(df) > 0 and len(df) == len(files) else "CONDITIONAL" if len(df) > 0 else "FAIL",
    }
    summary_path.write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
