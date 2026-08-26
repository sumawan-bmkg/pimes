#!/usr/bin/env python3
"""Sweep Temperature T values 5.0-7.0 to find optimal calibration."""
import paramiko, time, json

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect("10.20.229.43", username="bmkg", password="precursor@admin2026!", timeout=30)

# We only need to re-run forward pass with different T, not full inference
# Since V8 model's forward has T parameter, we can compute all temperatures from saved logits
script = r"""
import h5py, numpy as np, torch, torch.nn.functional as F, sys, csv, time, json
from pathlib import Path

sys.path.insert(0, '/opt/pimes/laws')
sys.path.insert(0, '/opt/pimes/laws/ScalogramV3_V8_Repository/model')
from app.models.v8_model import V8SupConInference

# Load model once
v8inf = V8SupConInference(
    checkpoint_path='/opt/pimes/laws/checkpoints/v8_supcon_best.pth',
    device='cpu', strict_load=False
)
model = v8inf.model
model.eval()
print(f"Model loaded: {sum(p.numel() for p in model.parameters()):,} params")

# Process all 565 files saving raw logits
files = sorted(Path('/opt/pimes/laws/h5').glob('*.h5'))
all_logits = []

for i, fpath in enumerate(files):
    name = fpath.stem; parts = name.split('_')
    date_str = parts[2] if len(parts)>=3 else 'unknown'
    station = parts[1] if len(parts)>=3 else 'unknown'
    
    with h5py.File(str(fpath), 'r') as f:
        daily = f['daily']; station_grp = list(daily.keys())[0]
        grp = daily[station_grp]
        tensor = np.array(grp['tensors'][0], dtype=np.float32)
        cosmic = np.array(grp['cosmic_features'][0], dtype=np.float32)
    
    x_img = torch.from_numpy(tensor).unsqueeze(0)
    x_cosmic = torch.from_numpy(cosmic).unsqueeze(0)
    
    with torch.no_grad():
        out_det, _, _, _, _, _, _ = model(x_img, x_cosmic, T=1.0)
    
    all_logits.append({
        'date': date_str, 'station': station,
        'logit_0': out_det[0,0].item(),
        'logit_1': out_det[0,1].item()
    })
    
    if (i+1) % 100 == 0:
        print(f'  [{i+1}/{len(files)}]')

print(f"Logits collected: {len(all_logits)}")

# Now compute probabilities for multiple T values
results = {}
for T in [4.0, 4.5, 5.0, 5.3, 5.5, 5.7, 5.8, 5.9, 6.0, 6.1, 6.2, 6.3, 6.5, 7.0, 8.0]:
    probs = []
    for l in all_logits:
        l0 = l['logit_0']
        l1 = l['logit_1']
        e0 = np.exp(l0 / T)
        e1 = np.exp(l1 / T)
        p1 = e1 / (e0 + e1)
        probs.append(p1)
    
    above_50 = sum(1 for p in probs if p >= 0.50)
    above_30 = sum(1 for p in probs if p >= 0.30)
    above_70 = sum(1 for p in probs if p >= 0.70)
    above_80 = sum(1 for p in probs if p >= 0.80)
    pos_pct = above_50 / len(probs) * 100
    
    results[str(T)] = {
        'T': T,
        'min_p': round(min(probs), 4),
        'max_p': round(max(probs), 4),
        'mean_p': round(sum(probs)/len(probs), 4),
        'median_p': round(sorted(probs)[len(probs)//2], 4),
        'positive_0.50': above_50,
        'positive_pct': round(pos_pct, 1),
        'above_0.30': above_30,
        'above_0.70': above_70,
        'above_0.80': above_80,
        'n': len(probs)
    }

# Print table
print()
print(f"{'T':>5} {'Min':>8} {'Max':>8} {'Mean':>8} {'Med':>8} {'POS>=.50':>9} {'%':>5} {'>=.70':>6} {'>=.80':>6}")
print("-" * 65)
for T_str in sorted(results.keys(), key=lambda x: float(x)):
    r = results[T_str]
    print(f"{r['T']:>5.1f} {r['min_p']:>8.4f} {r['max_p']:>8.4f} {r['mean_p']:>8.4f} {r['median_p']:>8.4f} {r['positive_0.50']:>9} {r['positive_pct']:>5.1f}% {r['above_0.70']:>6} {r['above_0.80']:>6}")

# Save
with open('/opt/pimes/EWS_Deployment_V8/temperature_sweep.json', 'w') as f:
    json.dump(results, f, indent=2)
print("\nSaved to temperature_sweep.json")
"""

sftp = c.open_sftp()
with sftp.open("/tmp/t_sweep2.py", "w") as f:
    f.write(script)
sftp.close()
print("Uploaded sweep script (all 565)")
_, o, e = c.exec_command(
    "/home/bmkg/miniconda3/envs/pimes-prod/bin/python3 /tmp/t_sweep2.py 2>&1",
    timeout=600
)
out = o.read().decode()
print(out[:3000])

# Download results
sftp2 = c.open_sftp()
try:
    sftp2.get("/opt/pimes/EWS_Deployment_V8/temperature_sweep.json", r"D:\opt\pimes\EWS_Deployment_V8\temperature_sweep.json")
    with open(r"D:\opt\pimes\EWS_Deployment_V8\temperature_sweep.json") as f:
        data = json.load(f)
    print("\n=== Temperature Sweep (ALL 565 samples) ===")
    for T_str in sorted(data.keys(), key=lambda x: float(x)):
        r = data[T_str]
        print(f"T={r['T']:>4.1f}: min={r['min_p']:.4f} max={r['max_p']:.4f} mean={r['mean_p']:.4f} median={r['median_p']:.4f}  POS(.50)={r['positive_0.50']:>3}({r['positive_pct']:.1f}%)  >=.70={r['above_0.70']:>3}  >=.80={r['above_0.80']:>2}")
except Exception as ex:
    print(f"Download failed: {ex}")
sftp2.close()
c.close()
