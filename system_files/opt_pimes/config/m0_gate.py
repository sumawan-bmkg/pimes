import os
import psycopg2

def get_m0_gate():
    """Return (p_peak_threshold, quorum_threshold) from PostgreSQL settings.
    Falls back to defaults (0.75, 4) if not set.
    """
    conn = psycopg2.connect(
        host=os.getenv('PGHOST', 'localhost'),
        port=int(os.getenv('PGPORT', '5432')),
        dbname=os.getenv('PGDATABASE', 'pocc'),
        user=os.getenv('PGUSER', 'bmkg'),
        password=os.getenv('PGPASSWORD')
    )
    cur = conn.cursor()
    cur.execute("SELECT current_setting('M0_P_PEAK_THRESHOLD', true), current_setting('M0_QUORUM_THRESHOLD', true);")
    p_peak, quorum = cur.fetchone()
    cur.close()
    conn.close()
    p_peak_thr = float(p_peak) if p_peak not in (None, '') else 0.75
    quorum_thr = int(quorum) if quorum not in (None, '') else 4
    return p_peak_thr, quorum_thr
