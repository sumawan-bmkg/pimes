#!/usr/bin/env python3
"""Upload correct inference script and run on server."""
import paramiko, os, time
from pathlib import Path

local_dir = Path(r"D:\opt\pimes\EWS_Deployment_V8")
remote_dir = "/opt/pimes/EWS_Deployment_V8"

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect("10.20.229.43", username="bmkg", password="precursor@admin2026!", timeout=30)
sftp = c.open_sftp()

# Upload correct inference script
sftp.put(str(local_dir / "inference_v8_correct.py"), f"{remote_dir}/inference_v8_correct.py")
print("Uploaded inference_v8_correct.py")

# Check if weight exists
_, o, _ = c.exec_command(f"ls -la {remote_dir}/v3_v8_conv_fpr_best_weights.pth 2>/dev/null || echo 'MISSING'", timeout=10)
weight_status = o.read().decode().strip()
print("Weight:", weight_status[:80])

if "MISSING" in weight_status:
    print("Uploading weight (37MB)...")
    t0 = time.time()
    sftp.put(str(local_dir / "v3_v8_conv_fpr_best_weights.pth"), f"{remote_dir}/v3_v8_conv_fpr_best_weights.pth")
    print(f"Weight uploaded in {time.time()-t0:.0f}s")

sftp.close()

# Run inference (this uses checkpoints from laws/ dir)
print("\nRunning V8+TS6.3 inference on server...")
_, o, e = c.exec_command(
    f"cd /opt/pimes/laws && "
    f"/home/bmkg/miniconda3/envs/pimes-prod/bin/python3 {remote_dir}/inference_v8_correct.py "
    f"--input /opt/pimes/laws/h5 "
    f"--output {remote_dir}/prediction_v8_ts63.csv "
    f"--T 6.3 --threshold 0.5 --device cpu 2>&1 | tail -50",
    timeout=600
)
out = o.read().decode()
print(out[:3000])
err = e.read().decode()
if err.strip() and len(err) > len(out):
    print("ERR:", err[:500])

# Download results
sftp2 = c.open_sftp()
local_csv = local_dir / "prediction_v8_ts63.csv"
try:
    sftp2.get(f"{remote_dir}/prediction_v8_ts63.csv", str(local_csv))
    with open(local_csv) as f:
        print(f"\nDownloaded CSV: {len(f.readlines())} rows")
except Exception as ex:
    print(f"Download failed: {ex}")

# Check if exists on server
_, o, _ = c.exec_command(f"ls -la {remote_dir}/prediction_v8_ts63.csv 2>/dev/null || echo 'NOT FOUND'", timeout=10)
print("Server file:", o.read().decode()[:100])

sftp2.close()
c.close()
