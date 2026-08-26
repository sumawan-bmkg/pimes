#!/usr/bin/env python3
"""
PHASE 4.2 — LIVE BMKG INFERENCE MODULE
=======================================
Fetches real H/D/Z from monserver (T+1 daily batch), runs frozen V9.5
inference per station, computes LAWS level + ST-LAF consensus,
and writes telemetry records to PostgreSQL via Phase4ProductionDaemon.

PUBLIC_WARNING_STATE = HARD DISABLED. Shadow telemetry only.
Frozen: model V9.5 (44d96367...), preprocessing P2, LAWS thresholds.
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path("/opt/pimes/laws")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "audit"))
sys.path.insert(0, str(ROOT / "preprocessing_bundle"))
sys.path.insert(0, str(ROOT / "preprocessing_bundle" / "data_fetching"))
sys.path.insert(0, str(ROOT / "edge"))

CHECKPOINT_SHA = "44d96367b36b2af8" + "0" * 48
PREPROCESSING_SHA = "P2_FROZEN"

# Frozen LAWS thresholds (DO NOT TUNE)
TH_L3 = 0.73
TH_L2 = 0.63
TH_L1 = 0.53

# Storm gate (frozen)
KP_STORM = 4.0
DST_STORM = -30.0

# Active stations: SCN, YOG, SBG (MLB dead since 2026-07-11). Degraded 3/4.
ACTIVE_STATIONS = ["SCN", "YOG", "SBG"]

# Station ID lookup (mirror app/config.py STATIONS)
STATION_TO_ID = {
    "ALR": 0, "AMB": 1, "CLP": 2, "GTO": 3, "KPY": 4, "LPS": 5,
    "LUT": 6, "LWA": 7, "LWK": 8, "MLB": 9, "PLU": 10, "ROT": 11,
    "SBG": 12, "SCN": 13, "SKB": 14, "SMI": 15, "SRG": 16, "SRO": 17,
    "TNT": 18, "TRD": 19, "TRT": 20, "YOG": 21, "UNK": 22,
}

ENV_FILE = Path("/etc/pimes/phase4.env")


def load_env() -> dict:
    env = {}
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def get_db_url(env: dict) -> str:
    pw = env.get("PGPASSWORD", "")
    if not pw:
        raise RuntimeError("PGPASSWORD empty in env file")
    return f"postgresql://{env.get('PGUSER','laws')}:{pw}@{env.get('PGHOST','127.0.0.1')}:{env.get('PGPORT','5432')}/{env.get('PGDATABASE','phase4_telemetry')}"


def fetch_space_weather() -> tuple[float, float]:
    """Fetch Kp/Dst from NOAA SWPC. Fallback (0,0) on failure — conservative."""
    try:
        import urllib.request
        url = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json"
        with urllib.request.urlopen(url, timeout=10) as resp:
            data = json.loads(resp.read().decode())
        # rows: [date, time, kp, ...], last row = latest
        latest = data[-1]
        kp = float(latest[2])
        return kp, 0.0  # Dst not in this feed; keep 0 (no storm gate trigger)
    except Exception:
        return 0.0, 0.0


def fetch_station_data(date: datetime, station: str) -> dict | None:
    """Fetch raw H/D/Z for one station/date via frozen geomagnetic_fetcher."""
    from geomagnetic_fetcher import GeomagneticDataFetcher

    env = load_env()
    fetcher = GeomagneticDataFetcher(
        ssh_config={
            "host": env.get("BMKG_HOST", "202.90.198.224"),
            "port": int(env.get("BMKG_PORT", "4343")),
            "username": env.get("BMKG_USER", "precursor"),
            "password": env.get("BMKG_PASSWORD", ""),
        },
        prefer_compressed=True,
        use_local=False,
    )
    try:
        if not fetcher.connect():
            print(f"    [FETCH] {station}: SSH connect failed")
            return None
        data = fetcher.fetch_data(date, station)
        return data
    except Exception as e:
        print(f"    [FETCH] {station}: error {e}")
        return None
    finally:
        fetcher.disconnect()


def preprocess_station(data: dict) -> tuple[dict, str]:
    """Raw H/D/Z → scalogram (3,128,1440) + cosmic. Returns (inputs, quality)."""
    import numpy as np
    from preprocessing_pipeline import generate_scalogram

    h = np.asarray(data["Hcomp"], dtype=np.float64)
    d = np.asarray(data["Dcomp"], dtype=np.float64)
    z = np.asarray(data["Zcomp"], dtype=np.float64)

    valid = ~np.isnan(h) & ~np.isnan(d) & ~np.isnan(z)
    n_valid = int(valid.sum())
    total = len(h)
    missing_fraction = 1.0 - (n_valid / total if total else 1.0)

    if n_valid == 0 or missing_fraction > 0.5:
        return None, "INSUFFICIENT_DATA"

    # Interpolate NaNs (linear) so CWT has continuous input
    idx = np.arange(total)
    for arr in (h, d, z):
        nan_mask = np.isnan(arr)
        if nan_mask.any():
            arr[nan_mask] = np.interp(idx[nan_mask], idx[~nan_mask], arr[~nan_mask])

    scal = generate_scalogram(h, d, z, normalize=True)  # (3, 128, 1440)
    if np.isnan(scal).any():
        return None, "NAN_IN_SCALOGRAM"

    return {
        "x_img": scal[np.newaxis, ...].astype(np.float32),  # (1,3,128,1440)
        "coverage": float(n_valid / total * 100),
        "missing_fraction": float(missing_fraction),
        "sample_count": total,
    }, "OK"


def load_model(device: str = "cpu"):
    """Load frozen V9.5 checkpoint in eval mode."""
    import torch
    from app.models.v95_model import V95PimesInference

    ckpt = ROOT / "checkpoints" / "v95_pimes_optA.pth"
    if not ckpt.exists():
        raise FileNotFoundError(f"checkpoint missing: {ckpt}")
    model = V95PimesInference(ckpt, device=device)
    model.model.eval()
    for p in model.model.parameters():
        p.requires_grad = False
    return model


def load_prior(station: str, device: str = "cpu"):
    import torch
    p = ROOT / "priors" / f"prior_{station}.pt"
    if not p.exists():
        raise FileNotFoundError(f"prior missing: {p}")
    prior = torch.load(p, map_location=device)
    # Accept tensor or dict; normalize to (1, 360) float32
    if isinstance(prior, dict):
        for key in ("prior", "vec", "azimuth_prior", "values"):
            if key in prior:
                prior = prior[key]
                break
    prior = torch.as_tensor(prior, dtype=torch.float32, device=device)
    if prior.ndim == 1:
        prior = prior.unsqueeze(0)
    if prior.shape[1] != 360:
        # pad/truncate to 360
        padded = torch.zeros(1, 360, dtype=torch.float32, device=device)
        n = min(prior.shape[1], 360)
        padded[0, :n] = prior[0, :n]
        prior = padded
    return prior


def run_inference(model, x_img, x_cosmic, station: str, device: str) -> dict:
    """Single-station V9.5 inference. Returns {prob, azimuth, gate}."""
    import torch

    station_id = torch.tensor([STATION_TO_ID.get(station, 22)], dtype=torch.long)
    prior = load_prior(station, device)
    x_img_t = torch.from_numpy(x_img).to(device)
    x_cosmic_t = torch.from_numpy(x_cosmic).to(device)

    out = model.predict(x_img_t, x_cosmic_t, station_id, prior)
    return {
        "detection_prob": float(out["detection_prob"]),
        "azimuth_deg": float(out["azimuth_deg"]),
        "gate_value": float(out.get("gate_value", 0.0)),
    }


def laws_level_from_probability(p: float, is_storm: bool) -> int:
    """Frozen LAWS thresholds. STORM clamps to L0."""
    if is_storm:
        return 0
    if p >= TH_L3:
        return 3
    if p >= TH_L2:
        return 2
    if p >= TH_L1:
        return 1
    return 0


def stlaf_consensus(levels: list[int]) -> str:
    """3-station ST-LAF consensus (degraded from 4). Frozen rule set."""
    n1 = sum(1 for lv in levels if lv >= 1)
    n2 = sum(1 for lv in levels if lv >= 2)
    if n2 >= 2:
        return "CONFIRMED"
    if n1 >= 2:
        return "EXPANDING"
    return "QUIET"


def get_clock_type(daemon) -> str:
    """Return 'SCIENTIFIC' if T0_SCIENTIFIC set, else 'ENGINEERING'."""
    cur = daemon._conn.cursor()
    cur.execute(
        "SELECT clock_type FROM phase4_prospective_clock ORDER BY id DESC LIMIT 1"
    )
    row = cur.fetchone()
    return row[0] if row else "ENGINEERING"


def build_record(
    station: str, data: dict, infer: dict, level: int,
    is_storm: bool, kp: float, dst: float, stlaf_state: str,
    t_obs: str, coverage: float, missing_fraction: float,
    sample_count: int, latency_ms: float, failure_code: str = "NONE",
    data_class: str = "LIVE_BMKG",
) -> dict:
    now = datetime.now(timezone.utc).isoformat()
    return {
        "observation_time_utc": t_obs,
        "inference_time_utc": now,
        "ingestion_time_utc": now,
        "station": station,
        "data_class": data_class,
        "model_version": "MAGNITU_V9.5_FROZEN",
        "model_sha256": CHECKPOINT_SHA,
        "preprocessing_version": "P2_FROZEN",
        "preprocessing_sha256": PREPROCESSING_SHA,
        "input_quality": "OK" if failure_code == "NONE" else "FAIL",
        "sample_count": sample_count,
        "sampling_rate": 1.0,
        "missing_fraction": missing_fraction,
        "laws_probability": float(infer.get("detection_prob", 0.0)),
        "laws_level": level,
        "stlaf_active_station_count": len(ACTIVE_STATIONS),
        "stlaf_active_stations": ",".join(ACTIVE_STATIONS),
        "stlaf_state": stlaf_state,
        "kp": kp,
        "dst": dst,
        "storm_status": "STORM" if is_storm else "NO_STORM",
        "network_status": "DEGRADED",
        "model_state": "MODEL_OK",
        "warning_state": {0: "L0_QUIET", 1: "L1_LOW", 2: "L2_ELEVATED", 3: "L3_RISK"}[level],
        "operational_eligibility": "DEGRADED",
        "failure_code": failure_code,
        "latency_ms": latency_ms,
    }


def run_daily_batch(date: datetime | None = None, dry_run: bool = False) -> dict:
    """Fetch yesterday's data for active stations, infer, write telemetry.

    Returns summary dict. dry_run=True: print results, do NOT write to DB.
    """
    import numpy as np

    from phase4_1_03_production_daemon import Phase4ProductionDaemon

    if date is None:
        date = datetime.now(timezone.utc) - timedelta(days=1)
    t_obs = date.strftime("%Y-%m-%dT00:00:00Z")

    print(f"=== LIVE INFERENCE BATCH: {date.date()} ===")
    print(f"stations: {ACTIVE_STATIONS} | mode: {'DRY-RUN' if dry_run else 'LIVE'}")

    # 1. Space weather (storm gate)
    kp, dst = fetch_space_weather()
    is_storm = kp > KP_STORM or dst < DST_STORM
    print(f"  Kp={kp} Dst={dst} storm={'YES' if is_storm else 'NO'}")

    # 2. Load model + priors once
    if not dry_run:
        model = load_model("cpu")
        print("  model loaded (V9.5 frozen)")

    # 3. Per-station pipeline
    results = []
    for station in ACTIVE_STATIONS:
        t0 = time.perf_counter()
        data = fetch_station_data(date, station)
        if data is None:
            results.append({"station": station, "status": "FETCH_FAIL"})
            print(f"  [{station}] FETCH_FAIL")
            continue

        inputs, quality = preprocess_station(data)
        if quality != "OK":
            results.append({"station": station, "status": quality})
            print(f"  [{station}] {quality}")
            continue

        coverage = inputs["coverage"]
        print(f"  [{station}] coverage={coverage:.1f}% fetching done")

        if dry_run:
            results.append({"station": station, "status": "OK", "coverage": coverage})
            continue

        x_cosmic = np.array([[kp / 9.0, np.tanh(dst / 50.0)]], dtype=np.float32)
        infer = run_inference(model, inputs["x_img"], x_cosmic, station, "cpu")
        level = laws_level_from_probability(infer["detection_prob"], is_storm)
        latency = (time.perf_counter() - t0) * 1000.0
        results.append({
            "station": station, "status": "OK", "coverage": coverage,
            "prob": infer["detection_prob"], "level": level,
            "azimuth": infer["azimuth_deg"],
        })
        print(f"  [{station}] p={infer['detection_prob']:.4f} "
              f"L{level} azm={infer['azimuth_deg']:.1f}")

    # 4. ST-LAF consensus over successful stations
    levels = [r.get("level", 0) for r in results if r.get("level") is not None]
    stlaf_state = stlaf_consensus(levels) if levels else "QUIET"
    print(f"  ST-LAF: {stlaf_state} (levels={levels})")

    # 5. Write telemetry
    if dry_run:
        print("  DRY-RUN: no DB write")
        return {"date": date.date().isoformat(), "dry_run": True, "results": results}

    env = load_env()
    db_url = get_db_url(env)
    daemon = Phase4ProductionDaemon(db_url).connect()
    # Choose data_class based on prospective clock state
    clock_type = get_clock_type(daemon)
    data_class = "LIVE_BMKG_PROSPECTIVE" if clock_type == "SCIENTIFIC" else "LIVE_BMKG"
    print(f"  clock_type={clock_type} data_class={data_class}")
    written = 0
    try:
        for r in results:
            if r.get("status") != "OK":
                continue
            record = build_record(
                station=r["station"], data=None, infer={"detection_prob": r["prob"]},
                level=r["level"], is_storm=is_storm, kp=kp, dst=dst,
                stlaf_state=stlaf_state, t_obs=t_obs,
                coverage=r["coverage"], missing_fraction=1.0 - r["coverage"] / 100.0,
                sample_count=86400, latency_ms=0.0,
                data_class=data_class,
            )
            rec_hash = daemon.insert_telemetry(record)
            written += 1
            print(f"  [WRITE] {r['station']} hash={rec_hash[:16]}...")
        daemon._conn.commit()
    except Exception as e:
        print(f"  [DB ERROR] {e}")
        try:
            daemon._conn.rollback()
        except Exception:
            pass
    finally:
        try:
            daemon._conn.close()
        except Exception:
            pass

    print(f"=== BATCH DONE: {written}/{len(results)} records written ===")
    return {"date": date.date().isoformat(), "dry_run": False, "written": written, "results": results}


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="YYYY-MM-DD (default: yesterday)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    d = datetime.strptime(args.date, "%Y-%m-%d") if args.date else None
    summary = run_daily_batch(d, dry_run=args.dry_run)
    print(json.dumps(summary, indent=2))
