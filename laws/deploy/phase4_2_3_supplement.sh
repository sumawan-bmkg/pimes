#!/bin/bash
set -uo pipefail
echo "[[PORTS]]"
ss -tlnp 2>/dev/null | grep -E ":8501|:8000|:5432" | head -8

echo "[[THRESHOLDS]]"
THRESH=$(find /opt/pimes/laws -maxdepth 3 -name "*threshold*" -o -maxdepth 3 -name "*policy*grid*" 2>/dev/null | head -5)
echo "$THRESH"
for f in $THRESH; do
  echo "--- $f ---"
  sudo -u laws /opt/pimes/venv/bin/python3 - "$f" <<'EOF'
import json, sys
try:
    d = json.load(open(sys.argv[1]))
    print(json.dumps(d, indent=2)[:800])
except Exception as e:
    print("ERR", e)
EOF
done

echo "[[POLICY FILES]]"
ls -la /opt/pimes/laws/phase2_policy_grid.csv /opt/pimes/laws/phase2_thresholds.json /opt/pimes/laws/config/*.json 2>/dev/null | head -10
echo "--- phase2_policy_grid.csv ---"
head -5 /opt/pimes/laws/phase2_policy_grid.csv 2>/dev/null

echo "[[ACCEPTANCE GATE Q01-Q12]]"
sudo -u laws /opt/pimes/venv/bin/python3 /opt/pimes/laws/validation/phase4_2_3_acceptance_gate.py 2>&1 | tail -25

echo "[[DAEMON ROUTES]]"
sudo -u laws /opt/pimes/venv/bin/python3 - <<'EOF'
import sys
sys.path.insert(0, "/opt/pimes/laws/phase4_deployment")
try:
    from phase4_1_03_production_daemon import phase4_router
    paths = sorted({getattr(r, "path", str(r)) for r in phase4_router.routes})
    print("ROUTES:")
    for p in paths:
        print("  ", p)
    bad = [p for p in paths if "warning" in p or "alert" in p or "publish" in p]
    print("WARNING_PATHS:", bad if bad else "NONE")
except Exception as e:
    print("ERR", e)
EOF

echo "[[HASH CHAIN FULL]]"
sudo -u laws /opt/pimes/venv/bin/python3 - <<'EOF'
import sys, json, hashlib
from datetime import datetime
import psycopg2, psycopg2.extras
env = {}
for line in open("/etc/pimes/phase4.env").read().splitlines():
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line: continue
    k, _, v = line.partition("=")
    env[k.strip()] = v.strip().strip('"').strip("'")
c = psycopg2.connect(host=env["PGHOST"], port=env["PGPORT"], user=env["PGUSER"],
                     password=env["PGPASSWORD"], dbname=env["PGDATABASE"])
q = c.cursor(cursor_factory=psycopg2.extras.DictCursor)
q.execute("SELECT id, observation_time_utc, station, laws_probability, laws_level, "
          "warning_state, operational_eligibility, data_class, previous_hash, record_hash "
          "FROM phase4_inference_telemetry ORDER BY id")
rows = q.fetchall()
def sha(s): return hashlib.sha256(s.encode()).hexdigest()
def canon(p): return json.dumps(p, sort_keys=True, separators=(",", ":"))
def canon_legacy(p): return json.dumps(p, sort_keys=True)
def fmt(dt):
    if dt.microsecond == 0 and dt.hour == 0 and dt.minute == 0 and dt.second == 0:
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    return dt.isoformat()
def payload_legacy(r):
    return {"laws_level": int(r["laws_level"]), "laws_probability": round(float(r["laws_probability"]), 4),
            "observation_time_utc": fmt(r["observation_time_utc"]), "station": r["station"]}
def payload_old(r):
    return {"observation_time_utc": fmt(r["observation_time_utc"]), "station": r["station"],
            "laws_probability": round(float(r["laws_probability"]), 6), "laws_level": int(r["laws_level"]),
            "warning_state": r["warning_state"], "operational_eligibility": r["operational_eligibility"]}
def payload_new(r):
    p = payload_old(r); p["data_class"] = r["data_class"]; return p
prev = "0" * 64
breaks = 0
first_break = None
for r in rows:
    hl = sha(prev + canon_legacy(payload_legacy(r)))
    ho = sha(prev + canon(payload_old(r)))
    hn = sha(prev + canon(payload_new(r)))
    if not (hl == r["record_hash"] or ho == r["record_hash"] or hn == r["record_hash"]):
        breaks += 1
        if first_break is None: first_break = r["id"]
    prev = r["record_hash"]
print("HASH_CHAIN: records=%d breaks=%d first_break=%s" % (len(rows), breaks, first_break))
print("CHAIN_VALID" if breaks == 0 else "CHAIN_BROKEN")
EOF

echo "DONE2"
