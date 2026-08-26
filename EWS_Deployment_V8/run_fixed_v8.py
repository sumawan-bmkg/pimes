#!/usr/bin/env python3
"""Upload fixed inference and run."""
import paramiko, time, json

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect("10.20.229.43", username="bmkg", password="precursor@admin2026!", timeout=30)
sftp = c.open_sftp()
sftp.put(r"D:\opt\pimes\EWS_Deployment_V8\inference_v8_fixed.py",
         "/opt/pimes/EWS_Deployment_V8/inference_v8_fixed.py")
sftp.close()
print("Uploaded inference_v8_fixed.py")

# Launch as nohup
c.exec_command(
    "cd /opt/pimes && nohup /home/bmkg/miniconda3/envs/pimes-prod/bin/python3 "
    "/opt/pimes/EWS_Deployment_V8/inference_v8_fixed.py "
    "--input /opt/pimes/laws/h5 "
    "--output /opt/pimes/EWS_Deployment_V8/prediction_v8_fixed_ts63.csv "
    "--T 6.3 --threshold 0.5 --device cpu > /tmp/v8_fixed.log 2>&1 &",
    timeout=10
)
print("Launched fixed inference in background")

# Wait and check
for attempt in range(20):
    time.sleep(15)
    _, o, _ = c.exec_command(
        "ps aux | grep inference_v8_fixed | grep -v grep | head -1",
        timeout=5
    )
    running = o.read().decode().strip()
    
    _, o, _ = c.exec_command(
        "ls -la /opt/pimes/EWS_Deployment_V8/prediction_v8_fixed_ts63.csv 2>/dev/null || echo NOTREADY",
        timeout=5
    )
    ready = o.read().decode().strip()
    
    _, o, _ = c.exec_command("cat /tmp/v8_fixed.log 2>/dev/null | tail -n 30", timeout=5)
    log = o.read().decode().strip()
    
    print(f"[{attempt*15+15}s] running={'YES' if running else 'NO'} csv={ready[:50]}")
    
    if log:
        print(f"  LOG: {log[-300:]}")
    
    if "NOTREADY" not in ready and not running:
        break

# Download
if "NOTREADY" not in ready:
    sftp2 = c.open_sftp()
    local = r"D:\opt\pimes\EWS_Deployment_V8\prediction_v8_fixed_ts63.csv"
    sftp2.get("/opt/pimes/EWS_Deployment_V8/prediction_v8_fixed_ts63.csv", local)
    sftp2.close()
    
    import csv, numpy as np
    rows = list(csv.DictReader(open(local)))
    probs = [float(r["detection_prob"]) for r in rows]
    classes = [int(r["detection_class"]) for r in rows]
    print(f"\n=== FIXED V8+TS6.3 (GNN weights properly loaded) ===")
    print(f"Samples: {len(rows)}")
    print(f"Min: {min(probs):.6f} Max: {max(probs):.6f} Mean: {sum(probs)/len(probs):.6f}")
    for th in [0.90, 0.80, 0.70, 0.60, 0.50, 0.40, 0.30, 0.20, 0.10, 0.05]:
        cnt = sum(1 for p in probs if p >= th)
        print(f"  >= {th:.2f}: {cnt:>4} ({cnt/len(probs)*100:5.1f}%)")
    
    # Compare with broken run
    try:
        old = list(csv.DictReader(open(r"D:\opt\pimes\EWS_Deployment_V8\prediction_v8_ts63.csv")))
        old_probs = [float(r["detection_prob"]) for r in old]
        print(f"\n=== BROKEN (GNN random): min={min(old_probs):.4f} max={max(old_probs):.4f} mean={sum(old_probs)/len(old_probs):.4f}")
    except:
        pass
else:
    print(f"\nLOG:\n{log}")
    _, o3, _ = c.exec_command("cat /tmp/v8_fixed.log 2>/dev/null", timeout=10)
    print("Full log:")
    print(o3.read().decode()[:2000])

c.close()
