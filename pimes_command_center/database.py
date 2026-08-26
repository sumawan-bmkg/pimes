"""
PIMES COMMAND CENTER V3.8 — PERSISTENT DATABASE ENGINE FOR LAPORAN HARIAN
Authority: Badan Meteorologi, Klimatologi, dan Geofisika (BMKG)
Storage: SQLite3 Database (pimes_command_center/data/daily_reports.db)
"""

import sqlite3
import json
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Any

DB_DIR = Path(__file__).parent / "data"
DB_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DB_DIR / "daily_reports.db"

def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # 1. Table: daily_reports
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS daily_reports (
        report_id TEXT PRIMARY KEY,
        report_date TEXT NOT NULL UNIQUE,
        revision INTEGER DEFAULT 1,
        run_id TEXT NOT NULL,
        generated_at TEXT NOT NULL,
        pipeline_status TEXT NOT NULL,
        overall_status TEXT NOT NULL,
        safety_status TEXT NOT NULL,
        warning_status TEXT NOT NULL,
        public_egress_bytes INTEGER DEFAULT 0,
        model_checkpoint TEXT NOT NULL,
        model_sha256 TEXT NOT NULL,
        threshold REAL DEFAULT 0.3714,
        station_expected INTEGER DEFAULT 24,
        station_available INTEGER DEFAULT 24,
        station_qc_pass INTEGER DEFAULT 24,
        station_qc_fail INTEGER DEFAULT 0,
        pipeline_stages_total INTEGER DEFAULT 10,
        pipeline_stages_passed INTEGER DEFAULT 10,
        pipeline_stages_failed INTEGER DEFAULT 0,
        report_json TEXT NOT NULL,
        report_sha256 TEXT NOT NULL,
        created_at TEXT NOT NULL
    );
    """)

    cursor.execute("CREATE INDEX IF NOT EXISTS idx_reports_date ON daily_reports(report_date);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_reports_status ON daily_reports(overall_status);")

    # 2. Table: daily_warnings
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS daily_warnings (
        warning_id TEXT PRIMARY KEY,
        report_id TEXT NOT NULL,
        run_id TEXT NOT NULL,
        warning_date TEXT NOT NULL,
        warning_status TEXT NOT NULL,
        warning_level TEXT NOT NULL,
        primary_station TEXT NOT NULL,
        secondary_stations TEXT NOT NULL,
        target_region TEXT NOT NULL,
        probability REAL NOT NULL,
        magnitude_min REAL,
        magnitude_max REAL,
        lead_time_days REAL,
        horizon_start TEXT,
        horizon_end TEXT,
        cap_id TEXT,
        authorization_status TEXT NOT NULL,
        internal_distribution_status TEXT NOT NULL,
        public_egress_bytes INTEGER DEFAULT 0,
        created_at TEXT NOT NULL,
        FOREIGN KEY (report_id) REFERENCES daily_reports(report_id)
    );
    """)

    cursor.execute("CREATE INDEX IF NOT EXISTS idx_warnings_date ON daily_warnings(warning_date);")

    # 3. Table: daily_station_results
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS daily_station_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        report_id TEXT NOT NULL,
        report_date TEXT NOT NULL,
        station_code TEXT NOT NULL,
        station_name TEXT NOT NULL,
        region TEXT NOT NULL,
        lat REAL NOT NULL,
        lon REAL NOT NULL,
        data_status TEXT NOT NULL,
        qc_status TEXT NOT NULL,
        freshness_status TEXT NOT NULL,
        sample_count INTEGER NOT NULL,
        expected_samples INTEGER NOT NULL,
        completeness_pct REAL NOT NULL,
        clock_offset_ms REAL,
        noise_floor_nt REAL,
        zh_ratio REAL,
        p_cal REAL,
        stage1_state TEXT NOT NULL,
        stage2_weight REAL,
        stage3_lead_days REAL,
        warning_tier TEXT NOT NULL,
        embedding_type TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (report_id) REFERENCES daily_reports(report_id),
        UNIQUE(report_id, station_code)
    );
    """)

    cursor.execute("CREATE INDEX IF NOT EXISTS idx_station_results ON daily_station_results(report_date, station_code);")

    conn.commit()
    conn.close()

def save_daily_report(report_data: Dict[str, Any], warnings_data: Optional[List[Dict[str, Any]]] = None, stations_data: Optional[List[Dict[str, Any]]] = None):
    conn = get_connection()
    cursor = conn.cursor()

    report_id = report_data["report_id"]
    report_date = report_data["report_date"]
    report_json_str = json.dumps(report_data, indent=2)
    report_sha256 = hashlib.sha256(report_json_str.encode("utf-8")).hexdigest()

    now_iso = datetime.now(timezone.utc).isoformat()

    cursor.execute("""
    INSERT INTO daily_reports (
        report_id, report_date, revision, run_id, generated_at, pipeline_status,
        overall_status, safety_status, warning_status, public_egress_bytes,
        model_checkpoint, model_sha256, threshold, station_expected, station_available,
        station_qc_pass, station_qc_fail, pipeline_stages_total, pipeline_stages_passed,
        pipeline_stages_failed, report_json, report_sha256, created_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(report_date) DO UPDATE SET
        revision = daily_reports.revision + 1,
        run_id = excluded.run_id,
        generated_at = excluded.generated_at,
        pipeline_status = excluded.pipeline_status,
        overall_status = excluded.overall_status,
        safety_status = excluded.safety_status,
        warning_status = excluded.warning_status,
        public_egress_bytes = excluded.public_egress_bytes,
        report_json = excluded.report_json,
        report_sha256 = excluded.report_sha256,
        created_at = excluded.created_at;
    """, (
        report_id,
        report_date,
        report_data.get("revision", 1),
        report_data["run_id"],
        report_data.get("generated_at", now_iso),
        report_data.get("pipeline_status", "COMPLETED"),
        report_data.get("overall_status", "SUCCESS"),
        report_data.get("safety_status", "PASS"),
        report_data.get("warning_status", "NO_WATCH"),
        report_data.get("public_egress_bytes", 0),
        report_data.get("model_checkpoint", "best_epoch24.pt"),
        report_data.get("model_sha256", "44d96367b36b2af835eb85041991269ea2a09145b83e0ae4c1531d56b580a938"),
        report_data.get("threshold", 0.3714),
        report_data.get("station_expected", 24),
        report_data.get("station_available", 24),
        report_data.get("station_qc_pass", 24),
        report_data.get("station_qc_fail", 0),
        report_data.get("pipeline_stages_total", 10),
        report_data.get("pipeline_stages_passed", 10),
        report_data.get("pipeline_stages_failed", 0),
        report_json_str,
        report_sha256,
        now_iso
    ))

    # Insert warnings if provided
    if warnings_data:
        cursor.execute("DELETE FROM daily_warnings WHERE report_id = ?;", (report_id,))
        for w in warnings_data:
            cursor.execute("""
            INSERT INTO daily_warnings (
                warning_id, report_id, run_id, warning_date, warning_status, warning_level,
                primary_station, secondary_stations, target_region, probability,
                magnitude_min, magnitude_max, lead_time_days, horizon_start, horizon_end,
                cap_id, authorization_status, internal_distribution_status, public_egress_bytes, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                w["warning_id"], report_id, w["run_id"], report_date, w["warning_status"],
                w["warning_level"], w["primary_station"], json.dumps(w.get("secondary_stations", [])),
                w["target_region"], w["probability"], w.get("magnitude_min"), w.get("magnitude_max"),
                w.get("lead_time_days"), w.get("horizon_start"), w.get("horizon_end"),
                w.get("cap_id"), w.get("authorization_status", "APPROVED"),
                w.get("internal_distribution_status", "DELIVERED"), w.get("public_egress_bytes", 0),
                now_iso
            ))

    # Insert station results if provided
    if stations_data:
        cursor.execute("DELETE FROM daily_station_results WHERE report_id = ?;", (report_id,))
        for s in stations_data:
            cursor.execute("""
            INSERT INTO daily_station_results (
                report_id, report_date, station_code, station_name, region, lat, lon,
                data_status, qc_status, freshness_status, sample_count, expected_samples,
                completeness_pct, clock_offset_ms, noise_floor_nt, zh_ratio, p_cal,
                stage1_state, stage2_weight, stage3_lead_days, warning_tier, embedding_type, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                report_id, report_date, s["code"], s["name"], s.get("region", "JAVA"),
                s.get("lat", 0.0), s.get("lon", 0.0), s.get("data_status", "ONLINE"),
                s.get("qc_status", "PASS"), s.get("freshness_status", "FRESH"),
                s.get("sample_count", 86400), s.get("expected_samples", 86400),
                s.get("completeness_pct", 100.0), s.get("clock_offset_ms", 0.1),
                s.get("noise_floor_nt", 0.007), s.get("zh_ratio", 1.4),
                s.get("p_cal", 0.4), s.get("stage1_state", "NO_WATCH"),
                s.get("stage2_weight", 0.1), s.get("stage3_lead_days", 10.0),
                s.get("warning_tier", "TIER_1"), s.get("embedding_type", "DIRECT"),
                now_iso
            ))

    conn.commit()
    conn.close()

def get_report_by_date(date_str: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM daily_reports WHERE report_date = ?;", (date_str,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return None

    report = json.loads(row["report_json"])
    report["report_sha256"] = row["report_sha256"]
    report["revision"] = row["revision"]
    return report

def get_latest_report() -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM daily_reports ORDER BY report_date DESC LIMIT 1;")
    row = cursor.fetchone()
    conn.close()

    if not row:
        return None

    report = json.loads(row["report_json"])
    report["report_sha256"] = row["report_sha256"]
    report["revision"] = row["revision"]
    return report

def get_reports_history(status_filter: Optional[str] = None, limit: int = 30) -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()

    if status_filter and status_filter.upper() != "ALL":
        cursor.execute("SELECT report_id, report_date, run_id, generated_at, pipeline_status, overall_status, safety_status, warning_status, report_sha256 FROM daily_reports WHERE warning_status LIKE ? ORDER BY report_date DESC LIMIT ?;", (f"%{status_filter}%", limit))
    else:
        cursor.execute("SELECT report_id, report_date, run_id, generated_at, pipeline_status, overall_status, safety_status, warning_status, report_sha256 FROM daily_reports ORDER BY report_date DESC LIMIT ?;", (limit,))

    rows = cursor.fetchall()
    conn.close()

    return [dict(r) for r in rows]

def get_available_dates() -> List[str]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT report_date FROM daily_reports ORDER BY report_date ASC;")
    rows = cursor.fetchall()
    conn.close()
    return [r["report_date"] for r in rows]

def get_station_detail(date_str: str, station_code: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM daily_station_results WHERE report_date = ? AND station_code = ?;", (date_str, station_code))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None
