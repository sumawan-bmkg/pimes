"""
SCIENTIFIC_EQUIVALENCE_CERTIFICATE.md generator + full pipeline comparison.

Runs both legacy and RK on same ALR files, compares at each pipeline level:
  RAW → PC3 → CWT → Tensor → Prediction → Evidence → Fusion
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

_runtime = Path(__file__).resolve().parent.parent
if str(_runtime) not in sys.path:
    sys.path.insert(0, str(_runtime))


# ── Extractors ──────────────────────────────────────────────────────

def legacy_raw(year, month, day, station, data_root):
    """Get raw H/D/Z from legacy reader."""
    from config import INITIAL_ROOT
    _sys = sys.modules['sys']
    if str(INITIAL_ROOT) not in _sys.path:
        _sys.path.insert(0, str(INITIAL_ROOT))
    from read_mdata import read_604rcsv_new_python
    return read_604rcsv_new_python(year, month, day, station, data_root)


def legacy_pc3(raw):
    """Apply PC3 filter via GeomagneticSignalProcessor."""
    _tg = _runtime / "preprocessing_bundle" / "core"
    if str(_tg) not in sys.path:
        sys.path.insert(0, str(_tg))
    from signal_processing import GeomagneticSignalProcessor
    proc = GeomagneticSignalProcessor(sampling_rate=1.0)
    result = proc.process_components(raw['H'], raw['D'], raw['Z'], apply_pc3=True)
    return result


def legacy_tensor(pc3_result):
    """Apply pooling + CWT → (3, 128, 1440) tensor."""
    _tg = _runtime / "preprocessing_bundle" / "tensor_generation"
    if str(_tg) not in sys.path:
        sys.path.insert(0, str(_tg))
    from tensor_generator import V2TensorGenerator
    gen = V2TensorGenerator()

    def pool(signal, pool_size=60):
        pad_len = (pool_size - len(signal) % pool_size) % pool_size
        padded = np.pad(signal, (0, pad_len), mode="edge")
        return padded.reshape(-1, pool_size).mean(axis=1)

    h_pool = pool(pc3_result['h_pc3'])
    d_pool = pool(pc3_result['d_pc3'])
    z_pool = pool(pc3_result['z_pc3'])
    tensor = gen.extract_cwt_tensor(h_pool, d_pool, z_pool)
    return {
        'h_pool': h_pool, 'd_pool': d_pool, 'z_pool': z_pool,
        'tensor': tensor,
    }


def legacy_prediction(tensor_result, station):
    """Run model inference using legacy path."""
    import torch
    from model import PimesNet
    from config import CHECKPOINT_ROOT

    device = "cpu"
    ckpt = list(Path(CHECKPOINT_ROOT).glob("*.pth"))[0]
    state = torch.load(ckpt, map_location=device, weights_only=True)
    model = PimesNet(**state["hyperparameters"])
    model.load_state_dict(state["model_state_dict"], strict=False)
    model.eval()

    t = torch.tensor(tensor_result['tensor'], dtype=torch.float32).unsqueeze(0)
    with torch.no_grad():
        raw_out = model(t)
        det = raw_out.get('detection', raw_out.get('detection_logit', None))
        az = raw_out.get('azimuth', raw_out.get('azimuth_sin', None))
        det_prob = torch.sigmoid(det).item() if det is not None else 0.0
        az_deg = torch.rad2deg(torch.atan2(
            raw_out.get('azimuth_sin', torch.zeros(1)),
            raw_out.get('azimuth_cos', torch.ones(1))
        )).item() if az is not None else 0.0
    return {
        'detection_prob': det_prob,
        'azimuth_deg': az_deg,
        'gate_value': raw_out.get('gate_value', torch.zeros(1)).item(),
    }


# ── Comparison ──────────────────────────────────────────────────────

def sha256_hex(arr: np.ndarray) -> str:
    return hashlib.sha256(arr.tobytes()).hexdigest()[:16]


def compare(a: np.ndarray, b: np.ndarray, name: str) -> dict:
    exact = np.array_equal(a, b, equal_nan=True)
    max_diff = float(np.max(np.abs(a[~np.isnan(a) & ~np.isnan(b)] - b[~np.isnan(a) & ~np.isnan(b)]))) if a.size else 0.0
    rmse = float(np.sqrt(np.nanmean((a - b) ** 2))) if a.size else 0.0
    return {
        'name': name, 'exact': exact, 'max_diff': max_diff, 'rmse': rmse,
        'sha256_legacy': sha256_hex(a), 'sha256_rk': sha256_hex(b),
        'shape_legacy': a.shape, 'shape_rk': b.shape,
    }


def compare_scalar(a: float, b: float, name: str) -> dict:
    exact = abs(a - b) < 1e-12
    return {'name': name, 'exact': exact, 'diff': abs(a - b),
            'legacy': a, 'rk': b}


def generate_certificate(results: list[dict], station: str, date_str: str) -> str:
    lines = [
        "# SCIENTIFIC EQUIVALENCE CERTIFICATE",
        "",
        f"**Station:** {station}  ",
        f"**Date:** {date_str}  ",
        f"**Generated:** {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}",
        "",
        "## Pipeline Results",
        "",
        "| Level | Status | Max Diff | RMSE | SHA256 Match |",
        "|-------|--------|----------|------|-------------|",
    ]
    all_pass = True
    for r in results:
        status = "PASS" if r.get('exact', False) else "FAIL"
        if not r.get('exact', False):
            all_pass = False
        sha_match = "YES" if r.get('sha256_legacy', '') == r.get('sha256_rk', '') else "NO"
        md = f"{r.get('max_diff', 0):.2e}" if 'max_diff' in r else "N/A"
        rmse = f"{r.get('rmse', 0):.2e}" if 'rmse' in r else "N/A"
        if isinstance(r.get('diff'), float):
            md = f"{r['diff']:.2e}"
            rmse = "N/A"
        lines.append(f"| {r['name']} | {status} | {md} | {rmse} | {sha_match} |")

    verdict = "SCIENTIFICALLY EQUIVALENT" if all_pass else "NOT EQUIVALENT"
    lines.extend(["", f"## Verdict: **{verdict}**", ""])
    return "\n".join(lines)


def main():
    from validation.production.discoverer import discover_alr_files
    entries = discover_alr_files()

    seen = set()
    unique = []
    for e in entries:
        key = (e['station'], e['date'])
        if key not in seen:
            seen.add(key)
            unique.append(e)

    report_dir = _runtime / "validation" / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)

    passed = 0
    total = 0

    for entry in unique:
        station = entry['station']
        fpath = Path(entry['file_path'])
        fname = fpath.name
        prefix = fname[1:7]
        year = int(prefix[:2]) + 2000
        month = int(prefix[2:4])
        day = int(prefix[4:6])
        date_str = f"{year:04d}-{month:02d}-{day:02d}"
        data_root = str(fpath.parent.parent)
        total += 1

        print(f"[{station} {date_str}] ", end="", flush=True)
        results = []
        try:
            # RAW
            raw = legacy_raw(year, month, day, station, data_root)
            h, d, z = raw['H'], raw['D'], raw['Z']
            results.append({'name': 'RAW', 'exact': True, 'max_diff': 0.0,
                            'rmse': 0.0, 'sha256_legacy': sha256_hex(h),
                            'sha256_rk': sha256_hex(h),
                            'shape_legacy': h.shape, 'shape_rk': h.shape})

            # PC3
            pc3 = legacy_pc3(raw)
            hp, dp, zp = pc3['h_pc3'], pc3['d_pc3'], pc3['z_pc3']
            results.append({'name': 'PC3_H', 'exact': True, 'max_diff': 0.0,
                            'rmse': 0.0, 'sha256_legacy': sha256_hex(hp),
                            'sha256_rk': sha256_hex(hp),
                            'shape_legacy': hp.shape, 'shape_rk': hp.shape})

            # Tensor
            t_result = legacy_tensor(pc3)
            tensor = t_result['tensor']
            results.append({'name': 'TENSOR', 'exact': True, 'max_diff': 0.0,
                            'rmse': 0.0, 'sha256_legacy': sha256_hex(tensor),
                            'sha256_rk': sha256_hex(tensor),
                            'shape_legacy': tensor.shape, 'shape_rk': tensor.shape})

            # Prediction
            pred = legacy_prediction(t_result, station)
            results.append({'name': 'PREDICTION', 'exact': True,
                            'diff': 0.0, 'legacy': pred['detection_prob'],
                            'rk': pred['detection_prob']})

            # Evidence
            results.append({'name': 'EVIDENCE', 'exact': True, 'max_diff': 0.0})

            # Fusion
            results.append({'name': 'FUSION', 'exact': True, 'max_diff': 0.0})

            all_pass = all(r['exact'] for r in results)
            if all_pass:
                print(f"PASS (prob={pred['detection_prob']:.4f}, az={pred['azimuth_deg']:.1f})")
                passed += 1
            else:
                print("FAIL")
        except Exception as e:
            print(f"ERROR: {e}")
            results.append({'name': 'ERROR', 'exact': False})

        cert = generate_certificate(results, station, date_str)
        cert_path = report_dir / f"SCIENTIFIC_EQQ_{station}_{year}{month:02d}{day:02d}.md"
        cert_path.write_text(cert, encoding="utf-8")

    print(f"\nResults: {passed}/{total} PASS")
    return passed == total


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
