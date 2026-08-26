"""Phase 4.1 — verify prospective clock T0 initialization."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from _helpers import get_db_url
import psycopg2

conn = psycopg2.connect(get_db_url())
cur = conn.cursor()
cur.execute("SELECT prospective_start_utc, model_sha256_at_start FROM phase4_prospective_clock ORDER BY id LIMIT 1")
row = cur.fetchone()
if not row:
    print("FAIL: prospective clock not initialized")
    sys.exit(1)
t0, sha = row
print(f"T0 = {t0}")
print(f"model_sha256_at_start = {sha[:16]}...")
conn.close()
print("PROSPECTIVE_CLOCK GATE PASS")

# Enforce: only records with observation_time_utc >= T0 count as prospective evidence.
# Pre-T0 records are ENGINEERING_TEST.
