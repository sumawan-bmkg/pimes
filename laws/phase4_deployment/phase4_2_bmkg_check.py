#!/usr/bin/env python3
"""Phase 4.2 - Check BMKG fetcher dependencies + SSH connectivity."""
import sys

print("=== PHASE 4.2 - BMKG FEED DEPENDENCY CHECK ===")

# 1. Dependencies
for mod in ["paramiko", "gzip", "struct", "numpy"]:
    try:
        m = __import__(mod)
        ver = getattr(m, "__version__", "stdlib")
        print(f"  [OK] {mod} {ver}")
    except ImportError as e:
        print(f"  [MISS] {mod}: {e}")

# 2. Try SSH connection to geomagnetic server (short timeout, non-blocking)
print("\n=== SSH CONNECTIVITY TEST ===")
try:
    import paramiko
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(
        hostname="202.90.198.224",
        port=4343,
        username="precursor",
        password="otomatismon",
        timeout=10,
    )
    stdin, stdout, stderr = client.exec_command("echo BMKG_SSH_OK && hostname && date -u +%Y-%m-%dT%H:%M:%SZ")
    out = stdout.read().decode().strip()
    err = stderr.read().decode().strip()
    print(f"  SSH_CONNECT: OK")
    print(f"  REMOTE: {out}")
    if err:
        print(f"  REMOTE_ERR: {err}")
    client.close()
except Exception as e:
    print(f"  SSH_CONNECT: FAIL - {e}")
    sys.exit(0)  # don't fail the whole check for connectivity
