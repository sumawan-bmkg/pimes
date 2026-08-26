#!/usr/bin/env python3
"""Identify unmatched hash records and try all known payload variants."""
import hashlib, json
from datetime import datetime

def sha(s): return hashlib.sha256(s.encode()).hexdigest()
def canon_spaced(p): return json.dumps(p, sort_keys=True)
def canon_compact(p): return json.dumps(p, sort_keys=True, separators=(",", ":"))

def fmt_ts(dt):
    if dt.microsecond == 0 and dt.hour == 0 and dt.minute == 0 and dt.second == 0:
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    return dt.isoformat()

import psycopg2
env = {}
for line in open("/etc/pimes/phase4.env").read().splitlines():
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line: continue
    k, _, v = line.partition("=")
    env[k.strip()] = v.strip().strip('"').strip("'")
conn = psycopg2.connect(host=env.get("PGHOST","127.0.0.1"), port=env.get("PGPORT","5432"),
                        user=env.get("PGUSER","laws"), password=env.get("PGPASSWORD",""), dbname=env.get("PGDATABASE","phase4_telemetry"))
cur = conn.cursor()
cur.execute("SET TIME ZONE 'UTC'")

# Get all records, find UNMATCHED
cur.execute("SELECT id, observation_time_utc, inference_time_utc, ingestion_time_utc, station, "
            "laws_probability, laws_level, warning_state, operational_eligibility, "
            "data_class, previous_hash, record_hash FROM phase4_inference_telemetry ORDER BY id")
rows = cur.fetchall()
cols = [d[0] for d in cur.description]

GENESIS = "0"*64
prev = GENESIS
unmatched = []
matched_legacy = 0
matched_old = 0
matched_new = 0
total = 0

for row in rows:
    r = dict(zip(cols, row))
    total += 1
    obs = fmt_ts(r["observation_time_utc"])
    prob4 = round(float(r["laws_probability"]), 4)
    prob6 = round(float(r["laws_probability"]), 6)
    lvl = int(r["laws_level"])
    cl = r["data_class"] or "BOOTSTRAP"

    payloads = {
        "LEGACY4_SP": {
            "laws_level": lvl, "laws_probability": prob4,
            "observation_time_utc": obs, "station": r["station"]
        },
        "LEGACY4_CP": {
            "laws_level": lvl, "laws_probability": prob4,
            "observation_time_utc": obs, "station": r["station"]
        },
        "PG6_OLD_SP": {
            "observation_time_utc": obs, "station": r["station"],
            "laws_probability": prob6, "laws_level": lvl,
            "warning_state": r["warning_state"], "operational_eligibility": r["operational_eligibility"]
        },
        "PG6_OLD_CP": {
            "observation_time_utc": obs, "station": r["station"],
            "laws_probability": prob6, "laws_level": lvl,
            "warning_state": r["warning_state"], "operational_eligibility": r["operational_eligibility"]
        },
        "PG7_NEW_SP": {
            "observation_time_utc": obs, "station": r["station"],
            "data_class": cl, "laws_probability": prob6, "laws_level": lvl,
            "warning_state": r["warning_state"], "operational_eligibility": r["operational_eligibility"]
        },
        "PG7_NEW_CP": {
            "observation_time_utc": obs, "station": r["station"],
            "data_class": cl, "laws_probability": prob6, "laws_level": lvl,
            "warning_state": r["warning_state"], "operational_eligibility": r["operational_eligibility"]
        },
        # Maybe round for legacy wasn't 4 but raw float?
        "LEGACY4_RAW_FLOAT": {
            "laws_level": lvl, "laws_probability": float(r["laws_probability"]),
            "observation_time_utc": obs, "station": r["station"]
        },
    }

    found = False
    for name, p in payloads.items():
        if "SP" in name:
            c = canon_spaced(p)
        else:
            c = canon_compact(p)
        h = sha(r["previous_hash"] + c)
        if h == r["record_hash"]:
            found = True
            if "LEGACY" in name: matched_legacy += 1
            elif "OLD" in name: matched_old += 1
            elif "NEW" in name: matched_new += 1
            break
    if not found:
        if len(unmatched) < 10:
            unmatched.append({
                "id": r["id"], "station": r["station"], "obs": obs,
                "prob": r["laws_probability"], "prob4": prob4, "prob6": prob6,
                "lvl": lvl, "class": cl, "warning": r["warning_state"],
                "elig": r["operational_eligibility"], "prev16": r["previous_hash"][:16],
            })
    prev = r["record_hash"]

conn.close()

print(f"TOTAL: {total}")
print(f"LEGACY_SQLITE matched: {matched_legacy}")
print(f"PG_OLD matched: {matched_old}")
print(f"PG_NEW matched: {matched_new}")
print(f"UNMATCHED: {total - matched_legacy - matched_old - matched_new}")
print("\nFirst 10 unmatched:")
for u in unmatched:
    print(f"  id={u['id']} stn={u['station']} obs={u['obs']} prob={u['prob']} prob4={u['prob4']} lvl={u['lvl']} cls={u['class']} warn={u['warning']} elig={u['elig']} prev={u['prev16']}...")
