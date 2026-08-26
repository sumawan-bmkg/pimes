#!/usr/bin/env python3
"""Run sweep via paramiko with proper long timeout."""
import paramiko, time, json

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect("10.20.229.43", username="bmkg", password="precursor@admin2026!", timeout=30)

# Check if script exists on server
_, o, _ = c.exec_command("ls -la /tmp/t_sweep_full.py 2>/dev/null", timeout=5)
print("Script:", o.read().decode().strip()[:100])

# Run with nohup and check periodically
print("Launching sweep (nohup)...")
c.exec_command("nohup /home/bmkg/miniconda3/envs/pimes-prod/bin/python3 /tmp/t_sweep_full.py > /tmp/t_sweep2.log 2>&1 &", timeout=5)
time.sleep(3)

# Poll for completion (max 3 min)
for attempt in range(12):
    time.sleep(15)
    _, o, _ = c.exec_command("ps aux | grep t_sweep | grep -v grep | head -3", timeout=5)
    running = o.read().decode().strip()
    
    _, o, _ = c.exec_command("ls -la /opt/pimes/EWS_Deployment_V8/temperature_sweep.json 2>/dev/null || echo NOTREADY", timeout=5)
    json_status = o.read().decode().strip()
    
    print(f"  [{(attempt+1)*15}s] running={bool(running)} json={'READY' if 'NOTREADY' not in json_status else 'NOTREADY'}")
    
    if "NOTREADY" not in json_status and not running:
        break

# Get log
_, o, _ = c.exec_command("cat /tmp/t_sweep2.log 2>/dev/null", timeout=10)
log = o.read().decode()
print("\n=== SWEEP LOG ===")
print(log[:3000])

# Download if ready
if "Saved" in log or "temperature_sweep.json" in log:
    sftp = c.open_sftp()
    local = r"D:\opt\pimes\EWS_Deployment_V8\temperature_sweep.json"
    sftp.get("/opt/pimes/EWS_Deployment_V8/temperature_sweep.json", local)
    sftp.close()
    
    with open(local) as f:
        data = json.load(f)
    
    print("\n" + "="*70)
    print("  TEMPERATURE SWEEP RESULTS")
    print("="*70)
    for T_str in sorted(data.keys(), key=lambda x: float(x)):
        r = data[T_str]
        pct = r['positive_pct']
        print(f"T={r['T']:>4.1f}: min={r['min_p']:.4f} max={r['max_p']:.4f} mean={r['mean_p']:.4f} POS={r['positive_0.50']:>3}({pct:.1f}%)")
else:
    print("\nSweep not ready yet. Check /tmp/t_sweep2.log")

c.close()
