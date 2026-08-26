#!/usr/bin/env python3
"""Deep explore monserver: REALTIME dir + recent MLB files + ssd1 mount."""
import sys

env = {}
with open("/etc/pimes/phase4.env") as f:
    for line in f:
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, _, v = line.partition("=")
            env[k.strip()] = v.strip()

import paramiko

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(
    hostname="202.90.198.224",
    port=4343,
    username=env.get("BMKG_USER", "precursor"),
    password=env.get("BMKG_PASSWORD", ""),
    timeout=15,
)
sftp = client.open_sftp()


def ls(path):
    try:
        return True, sftp.listdir(path)
    except Exception as e:
        return False, [f"ERR:{e}"]


def ls_detail(path):
    """List with sizes and mtimes."""
    try:
        entries = []
        for attr in sftp.listdir_attr(path):
            entries.append(f"{attr.filename} ({attr.st_size:,}B, {attr.st_mtime})")
        return True, entries
    except Exception as e:
        return False, [f"ERR:{e}"]


print("=== REALTIME DIR ===")
ok, rt = ls("/home/precursor/SEISMO/REALTIME")
print(f"REALTIME: {rt[:30] if ok else 'FAIL'}")

# Explore REALTIME subdirs
for sub in (rt if ok else []):
    if sub in (".", ".."):
        continue
    p = f"/home/precursor/SEISMO/REALTIME/{sub}"
    ok2, e2 = ls(p)
    print(f"  REALTIME/{sub}: {e2[:15] if ok2 else 'FAIL'}")

print("\n=== MLB SData/2607 DETAIL (most recent month) ===")
ok, entries = ls_detail("/home/precursor/SEISMO/DATA/MLB/SData/2607")
for e in (entries[:25] if ok else []):
    print(f"  {e}")

print("\n=== MLB Nowrec (current record?) ===")
ok, entries = ls_detail("/home/precursor/SEISMO/DATA/MLB/Nowrec")
for e in (entries[:15] if ok else []):
    print(f"  {e}")

print("\n=== SCN SData dirs ===")
ok, dirs = ls("/home/precursor/SEISMO/DATA/SCN/SData")
print(f"  {dirs[:20] if ok else 'FAIL'}")
if ok and "2608" in dirs:
    ok2, e2 = ls_detail("/home/precursor/SEISMO/DATA/SCN/SData/2608")
    for e in (e2[:15] if ok2 else []):
        print(f"  SCN/2608: {e}")

print("\n=== ssd1 mount ===")
ok, entries = ls("/mnt/ssd1")
print(f"  {entries[:20] if ok else 'FAIL'}")
for sub in (entries[:10] if ok else []):
    p = f"/mnt/ssd1/{sub}"
    ok2, e2 = ls(p)
    print(f"  ssd1/{sub}: {e2[:10] if ok2 else 'FAIL'}")

print("\n=== Recent MLB files anywhere (find via find cmd) ===")
stdin, stdout, stderr = client.exec_command(
    "find /home/precursor/SEISMO -name 'S26*.MLB*' -newermt '2026-08-01' 2>/dev/null | head -20"
)
out = stdout.read().decode().strip()
print(out if out else "  none newer than Aug 1")

stdin, stdout, stderr = client.exec_command(
    "find /home/precursor/SEISMO -name 'S26*.MLB*' 2>/dev/null | tail -15"
)
out = stdout.read().decode().strip()
print("\nlatest MLB files anywhere:")
print(out if out else "  none")

sftp.close()
client.close()
print("\n=== DONE ===")
