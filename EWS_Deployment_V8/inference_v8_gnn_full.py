#!/usr/bin/env python3
"""Full batch V8 GNN fixed: 565 samples, then sweep T."""
import torch, sys, h5py, numpy as np, time, csv, json
from pathlib import Path
from torch.nn import functional as F

ROOT = Path("/opt/pimes")
sys.path.insert(0, str(ROOT / "laws"))
sys.path.insert(0, str(ROOT / "laws" / "ScalogramV3_V8_Repository" / "model"))
from app.models.v8_model import V8SupConInference

KEY_REMAP = {
    "gnn.gat1.a": "gnn.gat1_a", "gnn.gat1.W.weight": "gnn.gat1_W.weight",
    "gnn.gat1.norm.weight": "gnn.gat1_norm.weight", "gnn.gat1.norm.bias": "gnn.gat1_norm.bias",
    "gnn.gat2.a": "gnn.gat2_a", "gnn.gat2.W.weight": "gnn.gat2_W.weight",
    "gnn.gat2.norm.weight": "gnn.gat2_norm.weight", "gnn.gat2.norm.bias": "gnn.gat2_norm.bias",
    "gnn.consensus.k_sensitivity": "gnn.k_sensitivity",
}

print("Loading model...", flush=True)
v = V8SupConInference(checkpoint_path=str(ROOT / "laws" / "checkpoints" / "v8_supcon_best.pth"), device="cpu", strict_load=False)
m = v.model
ck = torch.load(str(ROOT / "laws" / "checkpoints" / "v8_supcon_best.pth"), map_location="cpu", weights_only=False)
remapped = {KEY_REMAP.get(k, k): v2 for k, v2 in ck.items()}
missing, _ = m.load_state_dict(remapped, strict=False)
assert len(missing) == 0, str(missing)
m.eval()
print("GNN loaded OK", flush=True)

files = sorted((ROOT / "laws" / "h5").glob("*.h5"))
print(f"Files: {len(files)}", flush=True)

all_logits = []
t0 = time.time()

for i, fpath in enumerate(files):
    st0 = time.time()
    name = fpath.stem; parts = name.split("_")
    date_str = parts[2] if len(parts) >= 3 else parts[0]
    station = parts[1] if len(parts) >= 3 else "UKN"
    
    with h5py.File(str(fpath), 'r') as h:
        grp = h["daily"][list(h["daily"].keys())[0]]
        x_img = torch.from_numpy(np.array(grp["tensors"][0], dtype=np.float32)).unsqueeze(0)
        x_cos = torch.from_numpy(np.array(grp["cosmic_features"][0], dtype=np.float32)).unsqueeze(0)
    
    with torch.no_grad():
        out_det, _, _, _, _, _, _ = m(x_img, x_cos, T=6.3)
    
    logit0 = out_det[0, 0].item() * 6.3  # un-scale to raw
    logit1 = out_det[0, 1].item() * 6.3
    
    all_logits.append({"date": date_str, "station": station, "logit0": round(logit0, 6), "logit1": round(logit1, 6)})
    
    if (i+1) % 25 == 0 or i == 0:
        elapsed = time.time() - t0
        print(f"  [{i+1}/{len(files)}] {elapsed:.0f}s ({elapsed/(i+1):.1f}s/samp)", flush=True)

# Save raw logits
with open(str(ROOT / "EWS_Deployment_V8" / "raw_logits_gnn.json"), "w") as f:
    json.dump(all_logits, f)

# Compute temperature sweep
l0 = np.array([l["logit0"] for l in all_logits])
l1 = np.array([l["logit1"] for l in all_logits])

print(f"\nRaw logits: l0_mean={l0.mean():.4f} l1_mean={l1.mean():.4f}", flush=True)
print(f"Raw logits range: l0=[{l0.min():.4f},{l0.max():.4f}] l1=[{l1.min():.4f},{l1.max():.4f}]", flush=True)

print(f"\n{'T':>5} {'Min':>8} {'Max':>8} {'Mean':>8} {'POS(.5)':>9} {'%':>6}", flush=True)
print("-" * 45)
for T in [1.0, 2.0, 3.0, 4.0, 5.0, 5.5, 6.0, 6.3, 7.0, 8.0, 10.0, 15.0, 20.0, 50.0, 100.0]:
    e0 = np.exp(l0 / T)
    e1 = np.exp(l1 / T)
    p1 = e1 / (e0 + e1)
    pos = int(np.sum(p1 >= 0.50))
    print(f"{T:>5.1f} {p1.min():>8.4f} {p1.max():>8.4f} {p1.mean():>8.4f} {pos:>9} {pos/len(p1)*100:>5.1f}%", flush=True)

# Save CSV at T=6.3
T_DEFAULT = 6.3
e0 = np.exp(l0 / T_DEFAULT)
e1 = np.exp(l1 / T_DEFAULT)
probs = e1 / (e0 + e1)

out_path = str(ROOT / "EWS_Deployment_V8" / "prediction_v8_gnn_full.csv")
with open(out_path, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["date","station","detection_prob"])
    for i, l in enumerate(all_logits):
        w.writerow([l["date"], l["station"], round(float(probs[i]), 6)])
print(f"\nSaved CSV: {out_path}", flush=True)
print(f"Total time: {time.time()-t0:.0f}s", flush=True)
