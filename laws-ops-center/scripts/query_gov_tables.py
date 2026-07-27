#!/usr/bin/env python3
"""Query governance tables — audit_log, decisions, warnings schema."""
import paramiko, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from paramiko import AutoAddPolicy

c = paramiko.SSHClient()
c.set_missing_host_key_policy(AutoAddPolicy())
c.connect("10.20.229.43", username="bmkg", password="precursor@admin2026!")

def run(cmd):
    _, s, e = c.exec_command(cmd)
    rc = s.channel.recv_exit_status()
    return rc, s.read().decode(errors="replace"), e.read().decode(errors="replace")

queries = [
    ("AUDIT_LOG", "SELECT column_name, data_type FROM information_schema.columns WHERE table_name='audit_log'"),
    ("DECISIONS", "SELECT column_name, data_type FROM information_schema.columns WHERE table_name='decisions'"),
    ("WARNINGS",  "SELECT column_name, data_type FROM information_schema.columns WHERE table_name='warnings'"),
    ("AUDIT_LOG SAMPLE", "SELECT * FROM audit_log ORDER BY created_at DESC LIMIT 3"),
    ("DECISIONS SAMPLE", "SELECT * FROM decisions ORDER BY created_at DESC LIMIT 3"),
    ("WARNINGS SAMPLE",  "SELECT * FROM warnings ORDER BY created_at DESC LIMIT 3"),
]

for label, sql in queries:
    _, out, _ = run("PGPASSWORD='Precursor@2026!' psql -U bmkg -d pocc -h localhost -c \"{}\" 2>&1".format(sql))
    print("=== {} ===".format(label))
    print(out[:800])

c.close()
