#!/usr/bin/env python3
"""Simple upload + run + download for V8+TS6.3 inference."""
import paramiko, time, sys
from pathlib import Path

local_dir = Path(r"D:\opt\pimes\EWS_Deployment_V8")
remote_dir = "/opt/pimes/EWS_Deployment_V8"

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect("10.20.229.43", username="bmkg", password="precursor@admin2026!", timeout=30)
sftp = c.open_sftp()

# Upload script only (weight already there)
sftp.put(str(local_dir / "inference_v8_correct.py"), f"{remote_dir}/inference_v8_correct.py")
print("Uploaded script")
sftp.close()

# Run
print("Running V8+TS6.3 inference on 565 H5 files (CPU)...")
_, o, e = c.exec_command(
    "cd /opt/pimes && "
    "/home/bmkg/miniconda3/envs/pimes-prod/bin/python3 "
    "/opt/pimes/EWS_Deployment_V8/inference_v8_correct.py "
    "--input /opt/pimes/laws/h5 "
    "--output /opt/pimes/EWS_Deployment_V8/prediction_v8_ts63.csv "
    "--T 6.3 --threshold 0.5 --device cpu 2>&1",
    timeout=600
)
out = o.read().decode()
print(out[:4000])
err = e.read().decode()
if err.strip() and len(err) > len(out):
    print("STDERR:", err[:500])

# Download
sftp2 = c.open_sftp()
local_csv = local_dir / "prediction_v8_ts63.csv"
try:
    sftp2.get(f"{remote_dir}/prediction_v8_ts63.csv", str(local_csv))
    with open(local_csv) as f:
        rows = f.readlines()
    print(f"\nDownloaded: {len(rows)-1} data rows")
except Exception as ex:
    print(f"Download failed: {ex}")
    # Check what files exist
    _, o, _ = c.exec_command(f"ls -la {remote_dir}/", timeout=10)
    print("Server dir:", o.read().decode())
sftp2.close()
c.close()
