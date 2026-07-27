#!/usr/bin/env python3
"""deploy_loc.py — SFTP deploy + systemd for LAWS Operations Center."""
import paramiko, os, time
from paramiko import AutoAddPolicy

SRV = "10.20.229.43"
USER = "bmkg"
PASS = "precursor@admin2026!"
REMOTE = "/opt/pimes/laws-ops-center"
LOCAL = r"d:\opt\pimes\laws-ops-center"

FILES = [
    "backend/__init__.py", "backend/auth.py", "backend/db.py", "backend/main.py",
    "backend/routes/__init__.py", "backend/routes/executive.py", "backend/routes/governance.py",
    "backend/routes/infrastructure.py", "backend/routes/operations.py",
    "frontend/css/loc.css", "frontend/index.html", "frontend/js/loc.js",
    "loc.yaml", "requirements.txt",
]


def run(cmd, client):
    _, stdout, stderr = client.exec_command(cmd)
    rc = stdout.channel.recv_exit_status()
    return rc, stdout.read().decode(), stderr.read().decode()


def main():
    print("=== Deploy LOC v0.1 ===")
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(AutoAddPolicy())
    client.connect(SRV, username=USER, password=PASS)
    print("Connected.")

    # Create directories
    dirs = set()
    for f in FILES:
        d = os.path.dirname(os.path.join(REMOTE, f.replace("\\", "/")))
        if d:
            dirs.add(d)
    for d in sorted(dirs):
        run("mkdir -p " + d, client)
    print("Dirs created.")

    # Upload files
    sftp = client.open_sftp()
    for f in sorted(FILES):
        lp = os.path.join(LOCAL, f)
        rp = REMOTE + "/" + f.replace("\\", "/")
        print("  Upload " + f, end="")
        sftp.put(lp, rp)
        print(" OK")
    sftp.close()
    print("Files uploaded.")

    # Install deps
    run("cd " + REMOTE + " && pip3 install -q fastapi uvicorn asyncpg pyyaml httpx PyJWT", client)
    print("Deps installed.")

    # Create systemd service file via sftp
    svc = """[Unit]
Description=LAWS Operations Center
After=network.target

[Service]
Type=simple
User=bmkg
WorkingDirectory=%s
ExecStart=/usr/bin/python3 -m uvicorn backend.main:app --host 0.0.0.0 --port 9000
Restart=always
RestartSec=5
StandardOutput=append:%s/loc.log
StandardError=append:%s/loc.log

[Install]
WantedBy=multi-user.target
""" % (REMOTE, REMOTE, REMOTE)

    sftp2 = client.open_sftp()
    with sftp2.open("/tmp/laws-ops-center.service", "w") as f:
        f.write(svc)
    sftp2.close()

    rc, out, err = run(
        "sudo cp /tmp/laws-ops-center.service /etc/systemd/system/laws-ops-center.service && "
        "sudo systemctl daemon-reload && "
        "sudo systemctl enable laws-ops-center && "
        "sudo systemctl restart laws-ops-center",
        client,
    )
    print("systemd: rc=%d" % rc)
    if err:
        print("  stderr: %s" % err[:300])

    time.sleep(3)

    rc, out, _ = run("curl -s http://localhost:9000/api/health", client)
    print("Health: %s" % out[:200])

    rc, out, _ = run("sudo systemctl status laws-ops-center --no-pager --lines=5", client)
    print("Status:\n%s" % out[:500])

    client.close()
    print("DONE — LOC at http://%s:9000" % SRV)


if __name__ == "__main__":
    main()
