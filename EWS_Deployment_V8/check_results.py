#!/usr/bin/env python3
"""Check inference results on server."""
import paramiko, json

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect("10.20.229.43", username="bmkg", password="precursor@admin2026!", timeout=15)

# Check if output files exist
_, o, _ = c.exec_command("ls -la /opt/pimes/EWS_Deployment_V8/", timeout=10)
print("Files:\n", o.read().decode())

# Read CSV if exists
_, o, _ = c.exec_command("head -20 /opt/pimes/EWS_Deployment_V8/prediction_v8_ts6_3.csv 2>/dev/null || echo 'CSV NOT FOUND'", timeout=10)
print("CSV:\n", o.read().decode()[:1000])

# Read JSON if exists
_, o, _ = c.exec_command("cat /opt/pimes/EWS_Deployment_V8/prediction_v8_ts6_3.json 2>/dev/null || echo 'JSON NOT FOUND'", timeout=10)
print("JSON:\n", o.read().decode()[:2000])

# Try to run again more carefully
_, o, _ = c.exec_command("cd /opt/pimes && /home/bmkg/miniconda3/envs/pimes-prod/bin/python3 /opt/pimes/EWS_Deployment_V8/run_full_inference.py --input /opt/pimes/laws/h5 --weights /opt/pimes/EWS_Deployment_V8/v3_v8_conv_fpr_best_weights.pth --output /opt/pimes/EWS_Deployment_V8/prediction_v8_ts6_3.csv --threshold 0.5 --device cpu 2>&1 | tail -30", timeout=600)
out = o.read().decode()
print("Inference output:\n", out[:2000])

c.close()
