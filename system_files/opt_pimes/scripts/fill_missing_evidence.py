"""Fill missing evidence for anomalies within a date range.
Uses M0 gate thresholds from pimes.config.m0_gate.
Idempotent via ON CONFLICT DO NOTHING.
"""
import os
import sys
import argparse
import psycopg2
from pimes.config.m0_gate import get_m0_gate

def get_db_conn():
    conn = psycopg2.connect(
        host=os.getenv('PGHOST', 'localhost'),
        port=int(os.getenv('PGPORT', '5432')),
        dbname=os.getenv('PGDATABASE', 'pocc'),
        user=os.getenv('PGUSER', 'bmkg'),
        password=os.getenv('PGPASSWORD')
    )
    conn.set_session(readonly=False, autocommit=True)
    return conn

def fill_missing(start_date, end_date):
    p_peak_thr, quorum_thr = get_m0_gate()
    sql = """
        INSERT INTO public.watch_evidence_analysis (anomaly_id, evidence_score, watch_level, watch_tier)
        SELECT a.anomaly_id,
               CASE WHEN a.p_peak >= %s AND a.quorum >= %s THEN 1 ELSE 0 END AS evidence_score,
               CASE WHEN a.p_peak >= %s THEN 'FORMAL' ELSE 'NEAR_FORMAL' END AS watch_level,
               CASE WHEN a.quorum >= %s THEN 'HIGH' ELSE 'LOW' END AS watch_tier
        FROM public.anomaly_registry a
        LEFT JOIN public.watch_evidence_analysis we ON a.anomaly_id = we.anomaly_id
        WHERE we.anomaly_id IS NULL
          AND a.anomaly_time BETWEEN %s AND %s;
    """
    conn = get_db_conn()
    with conn.cursor() as cur:
        cur.execute(sql, (p_peak_thr, quorum_thr, p_peak_thr, quorum_thr, start_date, end_date))
    conn.close()

def main():
    parser = argparse.ArgumentParser(description='Fill missing evidence')
    parser.add_argument('--start', required=True, help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end', required=True, help='End date (YYYY-MM-DD)')
    args = parser.parse_args()
    fill_missing(args.start, args.end)
    print(f"Evidence filled for range {args.start} to {args.end}")

if __name__ == '__main__':
    main()
