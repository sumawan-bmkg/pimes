#!/usr/bin/env python3
"""Upload clean V8, run, wait, download."""
import paramiko, time, csv

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect("10.20.229.43", username="bmkg", password="precursor@admin2026!", timeout=30)
sftp = c.open_sftp()
sftp.put(r"D:\opt\pimes\EWS_Deployment_V8\inference_v8_clean.py",
         "/opt/pimes/EWS_Deployment_V8/inference_v8_clean.py")
sftp.close()
print("Uploaded clean script")

# Kill any previous runs
c.exec_command("pkill -f inference_v8 2>/dev/null", timeout=5)
time.sleep(1)

# Launch nohup
c.exec_command(
    "cd /opt/pimes && nohup /home/bmkg/miniconda3/envs/pimes-prod/bin/python3 "
    "/opt/pimes/EWS_Deployment_V8/inference_v8_clean.py "
    "--input /opt/pimes/laws/h5 "
    "--output /opt/pimes/EWS_Deployment_V8/prediction_v8_clean.csv "
    "--T 6.3 --threshold 0.5 --device cpu > /tmp/v8_clean.log 2>&1 &",
    timeout=10
)
print("Launched clean inference")

# Poll 
for attempt in range(24):  # 6 min max
    time.sleep(15)
    
    _, lo, _ = c.exec_command("cat /tmp/v8_clean.log 2>/dev/null | tail -n 20", timeout=5)
    log = lo.read().decode().strip()
    
    _, fo, _ = c.exec_command(
        "ls -la /opt/pimes/EWS_Deployment_V8/prediction_v8_clean.csv 2>/dev/null || echo NOTREADY",
        timeout=5
    )
    ready = fo.read().decode().strip()
    
    _, po, _ = c.exec_command("ps aux | grep inference_v8_clean | grep -v grep | head -1", timeout=5)
    running = po.read().decode().strip()
    
    print(f"[{attempt*15+15}s] {'R' if running else '-'} {'D' if 'NOTREADY' not in ready else '.'}")
    
    if log:
        last_line = log.split("\n")[-1]
        print(f"  {last_line}")
    
    if "Saved" in log:
        break

# Download
sftp2 = c.open_sftp()
local = r"D:\opt\pimes\EWS_Deployment_V8\prediction_v8_clean.csv"
try:
    sftp2.get("/opt/pimes/EWS_Deployment_V8/prediction_v8_clean.csv", local)
    sftp2.close()
    print("\n=== DOWNLOADED ===")
    rows = list(csv.DictReader(open(local)))
    probs = [float(r["detection_prob"]) for r in rows]
    print(f"Samples: {len(rows)}")
    print(f"Min: {min(probs):.6f}  Max: {max(probs):.6f}  Mean: {sum(probs)/len(probs):.6f}")
    for th in [0.99, 0.95, 0.90, 0.80, 0.70, 0.60, 0.50, 0.30, 0.10]:
        cnt = sum(1 for p in probs if p >= th)
        print(f"  >= {th:.2f}: {cnt:>4} ({cnt/len(probs)*100:.1f}%)")
except Exception as ex:
    print(f"\nDownload failed: {ex}")
    _, lo2, _ = c.exec_command("cat /tmp/v8_clean.log 2>/dev/null", timeout=10)
    print("\nFull log:")
    print(lo2.read().decode()[:2000])

c.close()
