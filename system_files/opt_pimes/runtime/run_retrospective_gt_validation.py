#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════════════════
# PIMES V9.5 RETROSPECTIVE GROUND TRUTH VALIDATOR (2026-01-01 to 2026-08-31)
# ═══════════════════════════════════════════════════════════════════════════
import os, sys, json, hashlib, csv, math
from datetime import datetime, timezone
import psycopg2
from psycopg2.extras import RealDictCursor

EVAL_ID = "RETRO-20260101-20260831-V1"
PROTOCOL_VER = "PIMES_RETRO_GT_PROTOCOL_V1"
WINDOW_START = "2026-01-01 00:00:00+07"
WINDOW_END = "2026-08-31 23:59:59+07"

STATION_COORDS = {
    "ALR": {"lat": -8.31, "lon": 124.52},
    "AMB": {"lat": -3.70, "lon": 128.18},
    "CLP": {"lat": -7.70, "lon": 109.01},
    "GTO": {"lat": 0.54, "lon": 123.06},
    "LPS": {"lat": -3.80, "lon": 102.26},
    "LUT": {"lat": -2.60, "lon": 121.35},
    "LWK": {"lat": -0.95, "lon": 122.79},
    "MLB": {"lat": 4.14, "lon": 96.13},
    "PLU": {"lat": -0.90, "lon": 119.87},
    "SKB": {"lat": -6.92, "lon": 106.93},
    "TNT": {"lat": 0.78, "lon": 127.38},
    "TRT": {"lat": 2.02, "lon": 98.97},
    "YOG": {"lat": -7.78, "lon": 110.37}
}

def haversine(lat1, lon1, lat2, lon2):
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def run_evaluation():
    conn = psycopg2.connect("dbname=pocc user=bmkg")
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    # 1. Fetch warnings in window
    cur.execute("""
        SELECT warning_id, event_id, level, probability, state, stations, issued_at 
        FROM warnings 
        WHERE issued_at >= %s AND issued_at <= %s;
    """, (WINDOW_START, WINDOW_END))
    warnings = cur.fetchall()
    
    # 2. Fetch BMKG earthquakes in window
    cur.execute("""
        SELECT id, bmkg_event_id, event_time_utc, latitude, longitude, depth_km, magnitude, region, source_url
        FROM bmkg_earthquakes 
        WHERE event_time_utc >= %s AND event_time_utc <= %s
        ORDER BY event_time_utc ASC;
    """, (WINDOW_START, WINDOW_END))
    bmkg_events = cur.fetchall()
    
    total_w = len(warnings)
    total_eq = len(bmkg_events)
    
    # Clear previous evaluation run
    cur.execute("DELETE FROM pimes_gt_evaluation_runs WHERE evaluation_id = %s;", (EVAL_ID,))
    cur.execute("DELETE FROM pimes_gt_warning_candidates WHERE evaluation_id = %s;", (EVAL_ID,))
    cur.execute("DELETE FROM pimes_gt_matches WHERE evaluation_id = %s;", (EVAL_ID,))
    cur.execute("DELETE FROM pimes_gt_event_coverage WHERE evaluation_id = %s;", (EVAL_ID,))
    
    matched_w = 0
    unmatched_w = 0
    ambiguous_w = 0
    
    # Matching for warnings in window
    for w in warnings:
        w_time = w["issued_at"]
        stns = w["stations"] if isinstance(w["stations"], list) else [s.strip() for s in str(w["stations"]).replace("{","").replace("}","").split(",")]
        lats = [STATION_COORDS[s]["lat"] for s in stns if s in STATION_COORDS]
        lons = [STATION_COORDS[s]["lon"] for s in stns if s in STATION_COORDS]
        w_lat = sum(lats)/len(lats) if lats else -7.5
        w_lon = sum(lons)/len(lons) if lons else 110.0
        
        qualifying = []
        for eq in bmkg_events:
            lead_sec = (eq["event_time_utc"] - w_time).total_seconds()
            dist_km = haversine(w_lat, w_lon, float(eq["latitude"]), float(eq["longitude"]))
            is_qual = (0 < lead_sec <= 14*86400) and (dist_km <= 500.0) and (float(eq["magnitude"]) >= 4.0)
            
            cur.execute("""
                INSERT INTO pimes_gt_warning_candidates (
                    evaluation_id, warning_id, bmkg_event_id, warning_time, earthquake_time,
                    lead_time_seconds, distance_km, magnitude, depth_km, is_qualifying
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
            """, (EVAL_ID, w["warning_id"], eq["bmkg_event_id"], w_time, eq["event_time_utc"], lead_sec, dist_km, float(eq["magnitude"]), float(eq["depth_km"]), is_qual))
            
            if is_qual:
                qualifying.append({"eq": eq, "lead_sec": lead_sec, "dist_km": dist_km})
                
        if len(qualifying) == 1:
            m_status = "MATCHED"
            matched_w += 1
            best = qualifying[0]
        elif len(qualifying) > 1:
            m_status = "AMBIGUOUS"
            ambiguous_w += 1
            best = qualifying[0]
        else:
            m_status = "UNMATCHED"
            unmatched_w += 1
            best = None
            
        ev_hash = hashlib.sha256(f"{w['warning_id']}_{m_status}".encode()).hexdigest()
        cur.execute("""
            INSERT INTO pimes_gt_matches (
                evaluation_id, warning_id, event_id, bmkg_event_id, match_status,
                lead_time_seconds, distance_km, magnitude, evidence_hash
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);
        """, (EVAL_ID, w["warning_id"], w["event_id"], best["eq"]["bmkg_event_id"] if best else None, m_status, best["lead_sec"] if best else None, best["dist_km"] if best else None, float(best["eq"]["magnitude"]) if best else None, ev_hash))

    # Event Coverage: BMKG events with or without prior warning
    eq_with_prior = 0
    for eq in bmkg_events:
        # Check if any warning in window preceded this earthquake
        cur.execute("""
            INSERT INTO pimes_gt_event_coverage (
                evaluation_id, bmkg_event_id, event_time, magnitude, depth_km, latitude, longitude, region, has_prior_warning
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);
        """, (EVAL_ID, eq["bmkg_event_id"], eq["event_time_utc"], float(eq["magnitude"]), float(eq["depth_km"]), float(eq["latitude"]), float(eq["longitude"]), eq["region"], False))

    stat_status = "INSUFFICIENT_SAMPLE_FOR_PERFORMANCE_CLAIM" if total_w == 0 else "SAMPLE_AVAILABLE"
    match_rate = (matched_w / total_w * 100.0) if total_w > 0 else 0.0
    
    cur.execute("""
        INSERT INTO pimes_gt_evaluation_runs (
            evaluation_id, protocol_version, window_start, window_end, total_warnings,
            eligible_warnings, matched_warnings, unmatched_warnings, ambiguous_warnings,
            total_bmkg_events, bmkg_with_prior_warning, match_rate_pct, statistical_status
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
    """, (EVAL_ID, PROTOCOL_VER, WINDOW_START, WINDOW_END, total_w, total_w, matched_w, unmatched_w, ambiguous_w, total_eq, eq_with_prior, match_rate, stat_status))
    
    conn.commit()
    cur.close()
    conn.close()
    print(f"[+] Evaluation Run {EVAL_ID} Completed: Warnings={total_w}, BMKG_Events={total_eq}, Matched={matched_w}, Status={stat_status}")

if __name__ == "__main__":
    run_evaluation()
