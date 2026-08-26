#!/usr/bin/env python3
"""Upload weight file and run inference properly."""
import paramiko, os, time

base = r"D:\opt\pimes\EWS_Deployment_V8"
weight_local = os.path.join(base, "v3_v8_conv_fpr_best_weights.pth")
remote_dir = "/opt/pimes/EWS_Deployment_V8"

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect("10.20.229.43", username="bmkg", password="precursor@admin2026!", timeout=30)

# Upload weight
sftp = c.open_sftp()
print(f"Uploading weight ({os.path.getsize(weight_local)} bytes)...")
t0 = time.time()
sftp.put(weight_local, f"{remote_dir}/v3_v8_conv_fpr_best_weights.pth")
t = time.time() - t0
print(f"Uploaded weight in {t:.1f}s")
sftp.close()

# Verify
_, o, _ = c.exec_command(f"sha256sum {remote_dir}/v3_v8_conv_fpr_best_weights.pth", timeout=30)
hash_out = o.read().decode().strip()
print("Server hash:", hash_out[:20])

# Now run inference
print("\nRunning inference...")
_, o, _ = c.exec_command(
    f"cd /opt/pimes && /home/bmkg/miniconda3/envs/pimes-prod/bin/python3 {remote_dir}/run_full_inference.py "
    f"--input /opt/pimes/laws/h5 "
    f"--weights {remote_dir}/v3_v8_conv_fpr_best_weights.pth "
    f"--output {remote_dir}/prediction_v8_ts6_3.csv "
    f"--threshold 0.5 --device cpu 2>&1",
    timeout=600
)
out = o.read().decode()
print(out[:3000])

# Download results
sftp2 = c.open_sftp()
local_csv = os.path.join(base, "prediction_v8_ts6_3.csv")
local_json = os.path.join(base, "prediction_v8_ts6_3.json")
try:
    sftp2.get(f"{remote_dir}/prediction_v8_ts6_3.csv", local_csv)
    with open(local_csv) as f:
        print(f"CSV: {len(f.readlines())} rows")
except:
    print("CSV NOT FOUND")
try:
    sftp2.get(f"{remote_dir}/prediction_v8_ts6_3.json", local_json)
    with open(local_json) as f:
        import json
        d = json.load(f)
        print(f"JSON: {d['n_samples']} samples, max P(det)={d['max_p']}, positive={d['n_positive']}")
except:
    print("JSON NOT FOUND")
sftp2.close()
c.close()
