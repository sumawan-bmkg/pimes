"""Phase 4.1 — verify PostgreSQL connectivity + schema."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from _helpers import get_db_url
import psycopg2

db_url = get_db_url()
conn = psycopg2.connect(db_url)
cur = conn.cursor()
cur.execute("SELECT version()")
print("PG version:", cur.fetchone()[0][:60])
cur.execute("SELECT current_database(), current_user")
print("db/user:", cur.fetchone())
cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY table_name")
tables = [r[0] for r in cur.fetchall()]
required = {"phase4_inference_telemetry", "phase4_station_health", "phase4_system_health",
            "phase4_daily_summary", "phase4_integrity_chain", "phase4_prospective_clock",
            "phase4_schema_version"}
missing = required - set(tables)
if missing:
    print("FAIL missing tables:", missing)
    sys.exit(1)
print("Schema OK. Tables:", len(tables))
conn.close()
print("POSTGRESQL GATE PASS")
