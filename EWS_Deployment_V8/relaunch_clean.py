#!/usr/bin/env python3
"""Relaunch clean V8 nohup, wait, download."""
import paramiko, time, csv

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect("10.20.229.43", username="bmkg", password="precursor@admin2026!", timeout=30)
sftp = c.open_sftp()

# Re-upload clean script (ensure latest)
sftp.put(r"D:\opt\pimes\EWS_Deployment_V8\inference_v8_clean.py",
         "/opt/pimes/EWS_Deployment_V8/inference_v8_clean.py")
sftp.close()
print("Uploaded")

# Kill stale, relaunch
c.exec_command("pkill -f inference_v8_clean 2>/dev/null", timeout=5)
time.sleep(1)
c.exec_command(
    "cd /opt/pimes && nohup /home/bmkg/miniconda3/envs/pimes-prod/bin/python3 "
    "/opt/pimes/EWS_Deployment_V8/inference_v8_clean.py "
    "--input /opt/pimes/laws/h5 "
    "--output /opt/pimes/EWS_Deployment_V8/prediction_v8_clean.csv "
    "--T 6.3 --threshold 0.5 --device cpu "
    "> /tmp/v8_clean2.log 2>&1 &",
    timeout=10
)
print("Launched")

# Poll
for attempt in range(30):
    time.sleep(15)
    _, lo, _ = c.exec_command("tail -n 10 /tmp/v8_clean2.log 2>/dev/null", timeout=5)
    log = lo.read().decode().strip()
    
    _, fo, _ = c.exec_command(
        "ls -la /opt/pimes/EWS_Deployment_V8/prediction_v8_clean.csv 2>/dev/null || echo NOTREADY",
        timeout=5
    )
    ready = fo.read().decode().strip()
    
    print(f"[{attempt*15+15}s] {log[-80:] if log else '...'}")
    
    if "Saved" in log:
        break
    if "ERROR" in log or "Traceback" in log:
        print("FAIL:", log)
        break

# Download
if "NOTREADY" not in ready:
    sftp2 = c.open_sftp()
    try:
        sftp2.get("/opt/pimes/EWS_Deployment_V8/prediction_v8_clean.csv",
                  r"D:\opt\pimes\EWS_Deployment_V8\prediction_v8_clean.csv")
        sftp2.close()
        rows = list(csv.DictReader(open(r"D:\opt\pimes\EWS_Deployment_V8\prediction_v8_clean.csv")))
        probs = [float(r["detection_prob"]) for r in rows]
        print(f"\n=== V8 GNN FIXED === {len(rows)} samples")
        print(f"Min: {min(probs):.6f}  Max: {max(probs):.6f}  Mean: {sum(probs)/len(probs):.6f}")
        for th in [0.99, 0.95, 0.90, 0.80, 0.70, 0.60, 0.50, 0.30, 0.10, 0.05]:
            cnt = sum(1 for p in probs if p >= th)
            print(f">= {th:.2f}: {cnt:>4} ({cnt/len(probs)*100:.1f}%)")
    except Exception as ex:
        print(f"DL failed: {ex}")

c.close()
