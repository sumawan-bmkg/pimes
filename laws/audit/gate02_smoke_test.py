"""
GATE 2 — RAW-TO-MODEL SMOKE TEST
=================================
1. Read real FRG604RC binary (ALR 2023-01-01)
2. PC3 bandpass filter
3. Temporal pooling (86400 -> 1440)
4. CWT scalogram (cmor1.5-1.0, 128 scales)
5. Polarization (H, Z, log1p(Z/H))
6. MAD normalization
7. V9.5 forward pass
8. Record SHA256 at every stage
"""

import sys, os, json, hashlib
import numpy as np
import torch

# Paths
sys.path.insert(0, r'd:\opt\pimes\laws')
sys.path.insert(0, r'd:\opt\pimes\laws\preprocessing_bundle')

MDATA_PATH = r'D:\multi\missing\mdata2'
CHECKPOINT = r'd:\opt\pimes\laws\checkpoints\v95_pimes_optA.pth'
COSMIC_CSV = r'd:\opt\pimes\laws\preprocessing_bundle\assets\cosmic_features_v3.csv'
AUDIT_DIR  = r'd:\opt\pimes\laws\audit'

STATION = 'ALR'
YEAR, MONTH, DAY = 2023, 1, 1

def sha256_array(arr):
    return hashlib.sha256(arr.tobytes()).hexdigest()

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1<<20), b''):
            h.update(chunk)
    return h.hexdigest()

# ══════════════════════════════════════════════════════════════
# STEP 1: Read raw FRG604RC binary
# ══════════════════════════════════════════════════════════════
print("=" * 60)
print("GATE 2 — RAW-TO-MODEL SMOKE TEST")
print("=" * 60)

import importlib.util
_spec = importlib.util.spec_from_file_location(
    'read_mdata',
    r'd:\opt\pimes\laws\preprocessing_bundle\data_fetching\read_mdata.py'
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
read_604rcsv_new_python = _mod.read_604rcsv_new_python


print(f"\n[1] Reading raw FRG604RC: {STATION} {YEAR}-{MONTH:02d}-{DAY:02d}")
raw = read_604rcsv_new_python(YEAR, MONTH, DAY, STATION, MDATA_PATH)
H_raw, D_raw, Z_raw = raw['H'], raw['D'], raw['Z']
print(f"    H shape: {H_raw.shape}, Z shape: {Z_raw.shape}")
print(f"    H range: [{np.nanmin(H_raw):.2f}, {np.nanmax(H_raw):.2f}]")
print(f"    Z range: [{np.nanmin(Z_raw):.2f}, {np.nanmax(Z_raw):.2f}]")
print(f"    NaN count H: {np.isnan(H_raw).sum()}, Z: {np.isnan(Z_raw).sum()}")

sha_h_raw = sha256_array(H_raw)
sha_z_raw = sha256_array(Z_raw)
print(f"    SHA256 H_raw: {sha_h_raw[:16]}...")
print(f"    SHA256 Z_raw: {sha_z_raw[:16]}...")

# ══════════════════════════════════════════════════════════════
# STEP 2: PC3 bandpass filter (0.022-0.1 Hz)
# ══════════════════════════════════════════════════════════════
print(f"\n[2] PC3 bandpass filter (0.022-0.1 Hz)")
from core.signal_processing import GeomagneticSignalProcessor

processor = GeomagneticSignalProcessor(sampling_rate=1.0)
h_pc3, h_mask = processor.bandpass_filter(H_raw)
z_pc3, z_mask = processor.bandpass_filter(Z_raw)
d_pc3, d_mask = processor.bandpass_filter(D_raw)

print(f"    h_pc3 shape: {h_pc3.shape}")
print(f"    h_pc3 range: [{h_pc3.min():.6f}, {h_pc3.max():.6f}]")
print(f"    Mask valid fraction: {h_mask.mean():.4f}")

sha_h_pc3 = sha256_array(h_pc3)
sha_z_pc3 = sha256_array(z_pc3)
print(f"    SHA256 h_pc3: {sha_h_pc3[:16]}...")

# ══════════════════════════════════════════════════════════════
# STEP 3: CWT scalogram generation
# ══════════════════════════════════════════════════════════════
print(f"\n[3] CWT scalogram (cmor1.5-1.0, 128 scales, pool 60->1440)")
from core.tensor_generator import V2TensorGenerator

gen = V2TensorGenerator(fs=1.0, wavelet='cmor1.5-1.0')
tensor_raw, _ = gen.generate_tensor(h_pc3, d_pc3, z_pc3, apply_pooling=True)

print(f"    Tensor shape: {tensor_raw.shape}")
print(f"    Expected: (3, 128, 1440)")
assert tensor_raw.shape == (3, 128, 1440), f"Shape mismatch: {tensor_raw.shape}"

sha_tensor_raw = sha256_array(tensor_raw)
print(f"    SHA256 tensor_raw: {sha_tensor_raw[:16]}...")

# ══════════════════════════════════════════════════════════════
# STEP 4: Polarization (H, Z, log1p(Z/H))
# ══════════════════════════════════════════════════════════════
print(f"\n[4] Polarization: compute_polarization + mad_norm")
from core.polarization import compute_polarization, mad_norm

# Extract H and Z CWT channels
h_cwt = torch.from_numpy(tensor_raw[0]).float()
z_cwt = torch.from_numpy(tensor_raw[2]).float()

x_pol = compute_polarization(h_cwt, z_cwt, eps=1e-6, quantile=0.995)
x_normed = mad_norm(x_pol)

print(f"    After polarization shape: {x_pol.shape}")
print(f"    After MAD norm shape: {x_normed.shape}")
print(f"    Channel stats after MAD norm:")
for ch, name in enumerate(['H_cwt', 'Z_cwt', 'log1p(Z/H)']):
    ch_data = x_normed[ch]
    print(f"      {name}: mean={ch_data.mean():.4f}, std={ch_data.std():.4f}")

sha_x_normed = sha256_array(x_normed.numpy())
print(f"    SHA256 x_normed: {sha_x_normed[:16]}...")

# ══════════════════════════════════════════════════════════════
# STEP 5: Prepare cosmic features (Kp, Dst)
# ══════════════════════════════════════════════════════════════
print(f"\n[5] Cosmic features (Kp, Dst)")
import pandas as pd
cosmic_df = pd.read_csv(COSMIC_CSV)
date_str = f"{YEAR}-{MONTH:02d}-{DAY:02d}"

# Try to find matching date
cosmic_df['date'] = pd.to_datetime(cosmic_df.iloc[:, 0]).dt.strftime('%Y-%m-%d')
row = cosmic_df[cosmic_df['date'] == date_str]

if len(row) > 0:
    # Look for Kp and Dst columns
    cols = cosmic_df.columns.tolist()
    print(f"    Cosmic CSV columns: {cols[:6]}...")
    kp_col = [c for c in cols if 'kp' in c.lower() or 'Kp' in c]
    dst_col = [c for c in cols if 'dst' in c.lower() or 'Dst' in c]
    if kp_col and dst_col:
        kp_val = float(row[kp_col[0]].values[0])
        dst_val = float(row[dst_col[0]].values[0])
    else:
        print(f"    WARNING: Could not find Kp/Dst columns, using defaults")
        kp_val, dst_val = 1.5, -15.0
else:
    print(f"    WARNING: No cosmic data for {date_str}, using defaults")
    kp_val, dst_val = 1.5, -15.0

# Normalize as model expects
kp_norm = kp_val / 9.0
dst_norm = float(np.tanh(dst_val / 50.0))
x_cosmic = torch.tensor([[kp_norm, dst_norm]], dtype=torch.float32)
print(f"    Kp={kp_val}, Dst={dst_val}")
print(f"    x_cosmic (normalized): {x_cosmic}")

# ══════════════════════════════════════════════════════════════
# STEP 6: Prepare station inputs
# ══════════════════════════════════════════════════════════════
print(f"\n[6] Station inputs")
from app.utils.prior_loader import get_prior_for_station

station_id, prior_vec = get_prior_for_station(STATION, device='cpu')
station_id_tensor = torch.tensor([station_id], dtype=torch.long)
prior_vec_tensor = prior_vec.unsqueeze(0)  # (1, 360)
print(f"    Station: {STATION}, ID: {station_id}")
print(f"    Prior vector shape: {prior_vec_tensor.shape}")

# ══════════════════════════════════════════════════════════════
# STEP 7: V9.5 forward pass
# ══════════════════════════════════════════════════════════════
print(f"\n[7] V9.5 forward pass")
sha_checkpoint = sha256_file(CHECKPOINT)
print(f"    Checkpoint SHA256: {sha_checkpoint[:16]}...")

# Prepare input tensor: (1, 3, 128, 1440)
x_img = x_normed.unsqueeze(0)  # (1, 3, 128, 1440)
print(f"    x_img shape: {x_img.shape}")
print(f"    x_cosmic shape: {x_cosmic.shape}")

from app.models.v95_model import V95PimesInference

model = V95PimesInference(checkpoint_path=CHECKPOINT, device='cpu')
result = model.predict(x_img, x_cosmic, station_id_tensor, prior_vec_tensor)

print(f"\n    === V9.5 OUTPUT ===")
print(f"    detection_prob:  {result['detection_prob']:.6f}")
print(f"    detection_class: {result['detection_class']}")
print(f"    azimuth_deg:     {result['azimuth_deg']:.2f}")
print(f"    azimuth_sin:     {result['azimuth_sin']:.6f}")
print(f"    azimuth_cos:     {result['azimuth_cos']:.6f}")
print(f"    gate_value:      {result['gate_value']:.6f}")

# ══════════════════════════════════════════════════════════════
# STEP 8: Determinism check — run again
# ══════════════════════════════════════════════════════════════
print(f"\n[8] Determinism check")
result2 = model.predict(x_img, x_cosmic, station_id_tensor, prior_vec_tensor)
det_match = abs(result['detection_prob'] - result2['detection_prob']) < 1e-7
azm_match = abs(result['azimuth_deg'] - result2['azimuth_deg']) < 1e-5
deterministic = det_match and azm_match
print(f"    Deterministic: {deterministic}")

# ══════════════════════════════════════════════════════════════
# STEP 9: Save audit record
# ══════════════════════════════════════════════════════════════
audit = {
    'gate': 'GATE_02_SMOKE_TEST',
    'station': STATION,
    'date': date_str,
    'raw_file': raw['filename'],
    'raw_samples': int(H_raw.shape[0]),
    'sha256_h_raw': sha_h_raw,
    'sha256_z_raw': sha_z_raw,
    'sha256_h_pc3': sha_h_pc3,
    'sha256_z_pc3': sha_z_pc3,
    'sha256_tensor_raw': sha_tensor_raw,
    'sha256_x_normed': sha_x_normed,
    'sha256_checkpoint': sha_checkpoint,
    'tensor_shape': list(tensor_raw.shape),
    'kp': kp_val,
    'dst': dst_val,
    'detection_prob': result['detection_prob'],
    'detection_class': result['detection_class'],
    'azimuth_deg': result['azimuth_deg'],
    'gate_value': result['gate_value'],
    'deterministic': deterministic,
    'result': 'PASS' if deterministic else 'FAIL',
}

out_path = os.path.join(AUDIT_DIR, 'phase3c_gate02_smoke.json')
with open(out_path, 'w') as f:
    json.dump(audit, f, indent=2)

print(f"\n{'=' * 60}")
print(f"GATE 2 RESULT: {'PASS' if deterministic else 'FAIL'}")
print(f"Audit saved: {out_path}")
print(f"{'=' * 60}")
