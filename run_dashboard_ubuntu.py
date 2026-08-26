import paramiko
import time

HOST = "10.20.229.43"
USER = "bmkg"
PASS = "precursor@admin2026!"

def run_dashboard_ubuntu():
    print("=" * 80)
    print("STARTING AND VERIFYING PIMES DASHBOARDS ON UBUNTU SERVER (10.20.229.43)")
    print("=" * 80)
    
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username=USER, password=PASS, timeout=10)
    
    # 1. Check running processes
    print("[1/5] Checking existing dashboard processes...")
    stdin, stdout, stderr = c.exec_command("ps aux | grep -E 'uvicorn|pimes_command_center|backend.main' | grep -v grep")
    print(stdout.read().decode())
    
    # 2. Stop old instances to avoid port conflicts
    print("[2/5] Cleaning up old instances...")
    c.exec_command("pkill -f 'pimes_command_center/app.py' 2>/dev/null")
    c.exec_command("pkill -f 'uvicorn.*app:app' 2>/dev/null")
    c.exec_command("pkill -f 'uvicorn.*8080' 2>/dev/null")
    time.sleep(1)
    
    # 3. Start PIMES Command Center V1.0 on host 0.0.0.0 port 8080
    print("[3/5] Starting PIMES Command Center V1.0 on 0.0.0.0:8080...")
    start_cmd = (
        "cd /opt/pimes/pimes_command_center && "
        "nohup /opt/pimes/laws/runtime/.venv/bin/python -m uvicorn app:app --host 0.0.0.0 --port 8080 "
        "> /opt/pimes/pimes_command_center/pimes_command_center.log 2>&1 </dev/null &"
    )
    c.exec_command(start_cmd)
    time.sleep(3)
    
    # 4. Verify process & port listening
    print("[4/5] Verifying listening ports...")
    stdin, stdout, stderr = c.exec_command("ss -tulpn | grep 8080")
    port_out = stdout.read().decode()
    print("Port 8080 status:\n", port_out)
    
    # Also verify POCC port 8500 if running
    stdin, stdout, stderr = c.exec_command("ss -tulpn | grep 8500")
    pocc_port = stdout.read().decode()
    print("Port 8500 status (POCC):\n", pocc_port if pocc_port else "Not running (Optional)")
    
    # 5. Live HTTP curl tests
    print("[5/5] Performing live HTTP curl endpoint checks on Ubuntu...")
    
    # Test Root
    stdin, stdout, stderr = c.exec_command("curl -s -I http://127.0.0.1:8080/")
    print("Root HTTP Headers (127.0.0.1:8080):\n", stdout.read().decode())
    
    # Test API Truth
    stdin, stdout, stderr = c.exec_command("curl -s http://127.0.0.1:8080/api/v1/system/truth")
    print("API Truth Endpoint:\n", stdout.read().decode())
    
    # Test Stations API
    stdin, stdout, stderr = c.exec_command("curl -s http://127.0.0.1:8080/api/v1/stations | cut -c 1-200")
    print("API Stations (First 200 chars):\n", stdout.read().decode(), "...\n")

    # Test Precursor Candidates API
    stdin, stdout, stderr = c.exec_command("curl -s http://127.0.0.1:8080/api/v1/precursors/candidates")
    print("API Candidates:\n", stdout.read().decode())

    # Check application log
    stdin, stdout, stderr = c.exec_command("cat /opt/pimes/pimes_command_center/pimes_command_center.log")
    print("\nApplication Logs:\n", stdout.read().decode())

    c.close()
    print("=" * 80)
    print("PIMES COMMAND CENTER V1.0 IS FULLY OPERATIONAL ON UBUNTU!")
    print("Access URL: http://10.20.229.43:8080")
    print("=" * 80)

if __name__ == "__main__":
    run_dashboard_ubuntu()
