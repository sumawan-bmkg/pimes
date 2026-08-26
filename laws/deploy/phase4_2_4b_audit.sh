#!/bin/bash
# PHASE 4.2.4B — RAW DATA FOCUSED INVENTORY (READ-ONLY)
set -uo pipefail

echo "[[SCN/YOG/SBG local dir tree]]"
for stn in SCN SBG YOG scn sbg yog; do
  echo "--- /opt/pimes/data/raw/$stn ---"
  find /opt/pimes/data/raw/$stn -type f 2>/dev/null | tail -8
done

echo ""
echo "[[SData dirs across all stations — recent files 2608]]"
find /opt/pimes/data/raw -path "*SData*" -name "S2608*.gz" -o -path "*SData*" -name "S2608*" 2>/dev/null | sort | tail -40

echo ""
echo "[[SCN/SBG/YOG specifically — any file 260817/260818]]"
find /opt/pimes/data/raw -type f \( -iname "S260817.SCN*" -o -iname "S260817.SBG*" -o -iname "S260817.YOG*" -o -iname "S260818.SCN*" -o -iname "S260818.SBG*" -o -iname "S260818.YOG*" \) 2>/dev/null

echo ""
echo "[[Remote monserver listing — SCN/SBG/YOG root]]"
sudo -u laws /opt/pimes/venv/bin/python3 - <<'EOF'
import sys
sys.path.insert(0, "/opt/pimes/laws/audit")
env = {}
for line in open("/etc/pimes/phase4.env").read().splitlines():
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line: continue
    k, _, v = line.partition("=")
    env[k.strip()] = v.strip().strip('"').strip("'")
import paramiko
cl = paramiko.SSHClient()
cl.set_missing_host_key_policy(paramiko.AutoAddPolicy())
try:
    cl.connect(env.get("BMKG_HOST","202.90.198.224"), port=int(env.get("BMKG_PORT","4343")),
               username=env.get("BMKG_USER","precursor"), password=env.get("BMKG_PASSWORD",""),
               timeout=20)
    # probe likely root paths
    for base in ["", "/mdata2", "/data", "/home/precursor"]:
        for stn in ["SCN","SBG","YOG"]:
            path = f"{base}/{stn}" if base else stn
            try:
                sftp = cl.open_sftp()
                try:
                    entries = sorted(sftp.listdir(path))[-6:]
                    print(f"  {path}: {entries}")
                except Exception as e:
                    pass
                finally:
                    sftp.close()
            except Exception:
                pass
    # try known fetcher base path discovery
    stdin, stdout, stderr = cl.exec_command("ls / 2>/dev/null")
    print("  / :", stdout.read().decode(errors="replace").strip()[:300])
    stdin, stdout, stderr = cl.exec_command("find / -maxdepth 3 -name 'S260817*' -o -name 'S260818*' 2>/dev/null | head -20")
    print("  find S260817/818:", stdout.read().decode(errors="replace").strip()[:500])
    cl.close()
except Exception as e:
    print("  remote ERR:", e)
EOF

echo "[[DONE2]]"
