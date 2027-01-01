# -*- coding: utf-8 -*-
"""
PIMES V9.5-R — CONTINUOUS GEOMAGNETIC EVIDENCE (CGE) HOURLY PIPELINE
Scheduled via: pimes-cge-evidence.service & pimes-cge-evidence.timer (Hourly)
Strictly Observational. Zero Warning Authority. Read-only against scientific core.
"""
import os, sys, json, logging
from pathlib import Path
from datetime import datetime, timezone, timedelta
import psycopg2
import psycopg2.extras

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("cge-pipeline")

CANONICAL_24 = [
    "ALR", "LUT", "LWK", "PLU", "AMB", "TRT", "GTO", "SMI", "TND", "YOG",
    "TNT", "TRD", "CLP", "SRO", "SKB", "SRG", "LPS", "LWA", "KPY", "JYP",
    "SCN", "GSI", "MLB", "SBG"
]
DATA_READY_13 = [
    "ALR", "AMB", "CLP", "GTO", "LPS", "LUT", "LWK", "MLB", "PLU", "SKB", "TNT", "TRT", "YOG"
]
PRODUCTION_THRESHOLD = 0.3714

def get_db_conn():
    os.environ.setdefault("PGPASSFILE", os.path.expanduser("~/.pgpass"))
    conn_kwargs = {
        "host": os.environ.get("PGHOST", "127.0.0.1"),
        "port": int(os.environ.get("PGPORT", "5432")),
        "dbname": os.environ.get("PGDATABASE", "pocc"),
        "user": os.environ.get("PGUSER", "bmkg"),
        "connect_timeout": int(os.environ.get("PGTIMEOUT", "10")),
    }
    pg_pw = os.environ.get("PGPASSWORD")
    if pg_pw:
        conn_kwargs["password"] = pg_pw
    return psycopg2.connect(**conn_kwargs)

def run_hourly_cge_sync():
    log.info("Starting CGE hourly synchronization pipeline...")
    
    # Load baselines
    base_file = Path("/opt/pimes/cge_processed/cge_station_baselines.json")
    if not base_file.exists():
        base_file = Path("d:/opt/pimes/cge_processed/cge_station_baselines.json")
        
    baselines = {}
    if base_file.exists():
        with open(base_file, "r") as f:
            baselines = json.load(f)
            
    now_utc = datetime.now(timezone.utc)
    today_str = now_utc.strftime("%Y-%m-%d")
    
    conn = get_db_conn()
    conn.autocommit = False
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    
    try:
        # 1. Read latest station results for today
        cur.execute("""
            SELECT station_id AS station,
                   COALESCE(calibrated_score, activity_index, 0.0) AS max_score,
                   COALESCE(calibrated_score, activity_index, 0.0) AS mean_score,
                   0.0 AS std_score,
                   1 AS evaluated_cycles,
                   1 AS valid_cycles
            FROM daily_station_results
            WHERE report_date = %s
        """, (today_str,))
        today_rows = {r['station']: r for r in cur.fetchall()}
        
        # 2. Read latest daily network summary for today
        cur.execute("""
            SELECT overall_status AS network_status,
                   warning_status AS m0_state,
                   COALESCE((summary_metrics->>'max_p_peak')::float, 0.0) AS max_p_peak,
                   COALESCE((summary_metrics->>'max_p_fused')::float, 0.0) AS max_p_fused,
                   COALESCE((summary_metrics->>'max_quorum')::int, 0) AS max_quorum,
                   COALESCE((summary_metrics->>'formal_warning_count')::int, 0) AS formal_warning_count
            FROM daily_reports
            WHERE report_date = %s
        """, (today_str,))
        rep_row = cur.fetchone() or {}
        
        evaluated_count = 0
        bg_count = 0
        weak_count = 0
        elev_count = 0
        prod_count = 0
        
        # 3. Process each canonical station
        for code in CANONICAL_24:
            b = baselines.get(code, {})
            is_ready = b.get("data_ready", code in DATA_READY_13)
            r = today_rows.get(code)
            
            if r and is_ready:
                evaluated_count += 1
                max_s = float(r['max_score']) if r['max_score'] is not None else 0.0
                mean_s = float(r['mean_score']) if r['mean_score'] is not None else 0.0
                val_cyc = int(r['valid_cycles']) if r['valid_cycles'] is not None else 0
                eval_cyc = int(r['evaluated_cycles']) if r['evaluated_cycles'] is not None else 0
                
                med = b.get("median", 0.0)
                mad = b.get("mad", 0.005)
                if mad == 0: mad = 0.005
                rob_z = (max_s - med) / (1.4826 * mad)
                
                # Empirical classification
                t_e1 = b.get("threshold_e1", med + 2.0 * 1.4826 * mad)
                t_e2 = b.get("threshold_e2", med + 3.5 * 1.4826 * mad)
                
                if max_s >= PRODUCTION_THRESHOLD:
                    level = "E3 PRODUCTION ANOMALY"
                    prod_count += 1
                elif max_s >= t_e2 or rob_z >= 3.5:
                    level = "E2 ELEVATED SIGNAL"
                    elev_count += 1
                elif max_s >= t_e1 or rob_z >= 2.0:
                    level = "E1 WEAK SIGNAL"
                    weak_count += 1
                else:
                    level = "E0 BACKGROUND"
                    bg_count += 1
                    
                cur.execute("""
                    INSERT INTO pimes_cge.daily_station_evidence (
                        date, station, evaluated_cycles, valid_cycles, max_score, mean_score,
                        median_score, baseline_median, baseline_mad, max_robust_z, max_percentile,
                        weak_signal_count, elevated_signal_count, production_anomaly_count,
                        longest_persistence, trend, daily_status, data_quality, availability
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (date, station) DO UPDATE SET
                        evaluated_cycles = EXCLUDED.evaluated_cycles,
                        valid_cycles = EXCLUDED.valid_cycles,
                        max_score = EXCLUDED.max_score,
                        mean_score = EXCLUDED.mean_score,
                        max_robust_z = EXCLUDED.max_robust_z,
                        daily_status = EXCLUDED.daily_status
                """, (
                    today_str, code, eval_cyc, val_cyc, max_s, mean_s,
                    med, med, mad, rob_z, 50.0,
                    1 if "E1" in level else 0,
                    1 if "E2" in level else 0,
                    1 if "E3" in level else 0,
                    1, "STABLE", level, "PASS", "AVAILABLE"
                ))
            else:
                cur.execute("""
                    INSERT INTO pimes_cge.daily_station_evidence (
                        date, station, evaluated_cycles, valid_cycles, max_score, mean_score,
                        median_score, baseline_median, baseline_mad, max_robust_z, max_percentile,
                        weak_signal_count, elevated_signal_count, production_anomaly_count,
                        longest_persistence, trend, daily_status, data_quality, availability
                    ) VALUES (%s, %s, 0, 0, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 0, 0, 0, NULL, 'INSUFFICIENT_DATA', 'UNAVAILABLE', 'FAIL', 'UNAVAILABLE')
                    ON CONFLICT (date, station) DO NOTHING
                """, (today_str, code))
                
        # 4. Insert/update network summary
        m0_st = rep_row.get('m0_state') or "BACKGROUND"
        f_cnt = rep_row.get('formal_warning_count') or 0
        p_pk = str(rep_row.get('max_p_peak') or "—")
        p_fs = str(rep_row.get('max_p_fused') or "—")
        q_cnt = str(rep_row.get('max_quorum') or "—")
        
        cur.execute("""
            INSERT INTO pimes_cge.daily_network_evidence (
                date, canonical_stations, data_ready, evaluated, background_stations,
                weak_signal_stations, elevated_signal_stations, production_anomaly_stations,
                anomaly_episodes, anomaly_clusters, max_p_peak, max_p_fused, max_quorum,
                m0_state, formal_warning_count, network_status, data_quality
            ) VALUES (%s, 24, 13, %s, %s, %s, %s, %s, 0, 0, %s, %s, %s, %s, %s, 'OPERATIONAL_EVIDENCE', 'PASS')
            ON CONFLICT (date) DO UPDATE SET
                evaluated = EXCLUDED.evaluated,
                background_stations = EXCLUDED.background_stations,
                weak_signal_stations = EXCLUDED.weak_signal_stations,
                elevated_signal_stations = EXCLUDED.elevated_signal_stations,
                production_anomaly_stations = EXCLUDED.production_anomaly_stations,
                m0_state = EXCLUDED.m0_state,
                formal_warning_count = EXCLUDED.formal_warning_count
        """, (
            today_str, evaluated_count, bg_count, weak_count, elev_count, prod_count,
            p_pk, p_fs, q_cnt, m0_st, f_cnt
        ))
        
        conn.commit()
        log.info(f"CGE hourly sync completed successfully for date {today_str}: {evaluated_count} evaluated ({bg_count} E0, {weak_count} E1, {elev_count} E2, {prod_count} E3).")
    except Exception as e:
        conn.rollback()
        log.error(f"Error in CGE hourly sync: {e}")
        raise e
    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    run_hourly_cge_sync()
