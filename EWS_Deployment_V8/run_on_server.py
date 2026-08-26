#!/usr/bin/env python3
"""Upload inference script + weights to server, run batch, download results."""
import paramiko, os, sys, time, json
from pathlib import Path

base = Path(r"D:\opt\pimes\EWS_Deployment_V8")

# Connect
c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect("10.20.229.43", username="bmkg", password="precursor@admin2026!", timeout=15)
sftp = c.open_sftp()

# Upload inference script
remote_dir = "/opt/pimes/EWS_Deployment_V8"
c.exec_command(f"mkdir -p {remote_dir}", timeout=5)

sftp.put(str(base / "inference_ews.py"), f"{remote_dir}/inference_ews.py")
print("Uploaded inference_ews.py")

sftp.put(str(base / "run_full_inference.py"), f"{remote_dir}/run_full_inference.py")
print("Uploaded run_full_inference.py")

sftp.close()
c.close()
print("Upload done")

# Run batch inference on server (conda env has torch, h5py, scipy)
c2 = paramiko.SSHClient()
c2.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c2.connect("10.20.229.43", username="bmkg", password="precursor@admin2026!", timeout=15)

# Run via conda env
cmd = f"""cd /opt/pimes && /home/bmkg/miniconda3/envs/pimes-prod/bin/python3 {remote_dir}/run_full_inference.py \
    --input /opt/pimes/laws/h5 \
    --weights {remote_dir}/v3_v8_conv_fpr_best_weights.pth \
    --output {remote_dir}/prediction_v8_ts6_3.csv \
    --threshold 0.5 \
    --device cpu"""

print("Running full batch inference on server...")
_, o, e = c2.exec_command(cmd, timeout=600)
out = o.read().decode()
err = e.read().decode()
print(out[:3000])
if err.strip():
    print("ERR:", err[:500])

# Download results
sftp2 = c2.open_sftp()
local_csv = base / "prediction_v8_ts6_3.csv"
local_json = base / "prediction_v8_ts6_3.json"
try:
    sftp2.get(f"{remote_dir}/prediction_v8_ts6_3.csv", str(local_csv))
    print(f"Downloaded: {local_csv}")
    with open(local_csv) as f:
        print(f"CSV rows: {len(f.readlines())}")
except:
    print("CSV download failed")
try:
    sftp2.get(f"{remote_dir}/prediction_v8_ts6_3.json", str(local_json))
    print(f"Downloaded: {local_json}")
    with open(local_json) as f:
        data = json.load(f)
        print(json.dumps(data, indent=2)[:2000])
except:
    print("JSON download failed")

sftp2.close()
c2.close()
