#!/usr/bin/env python3
"""Explore monserver directory structure to find actual data paths."""
import os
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
    """List directory, return (ok, entries)."""
    try:
        entries = sftp.listdir(path)
        return True, entries
    except FileNotFoundError:
        return False, []
    except Exception as e:
        return False, [f"ERR:{e}"]


print("=== EXPLORING MONSERVER ===")

# Top level
ok, top = ls("/home/precursor")
print(f"/home/precursor: {top[:20] if ok else 'FAIL'}")

# SEISMO
ok, seismo = ls("/home/precursor/SEISMO")
print(f"/home/precursor/SEISMO: {seismo[:20] if ok else 'FAIL'}")

ok, data = ls("/home/precursor/SEISMO/DATA")
print(f"/home/precursor/SEISMO/DATA: {data[:30] if ok else 'FAIL'}")

# Try MLB structure
for base in [
    "/home/precursor/SEISMO/DATA/MLB",
    "/home/precursor/SEISMO/DATA/MLB/SData",
    "/home/precursor/SEISMO/DATA/MLB/SData/2608",
    "/home/precursor/SEISMO/DATA/MLB/SData/2607",
    "/home/precursor/SEISMO/DATA/MLB/SData/202608",
]:
    ok, entries = ls(base)
    print(f"{base}: {'FOUND ' + str(entries[:8]) if ok else 'MISS'}")

# Search broadly - find any SData dirs
for path in ["/home/precursor", "/home/precursor/SEISMO"]:
    ok, entries = ls(path)
    if ok:
        print(f"\nTOP LEVEL {path}: {entries[:40]}")

# Try alternative roots
for root in ["/home", "/data", "/var/data", "/opt", "/mnt"]:
    ok, entries = ls(root)
    print(f"{root}: {entries[:15] if ok else 'MISS'}")

sftp.close()
client.close()
print("\n=== EXPLORATION DONE ===")
