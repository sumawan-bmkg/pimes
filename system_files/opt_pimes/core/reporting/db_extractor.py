# -*- coding: utf-8 -*-
"""
Database Extractor for PIMES Reporting (Strictly Read-Only).
Uses exact pocc schema.
"""
import psycopg2
import psycopg2.extras

def get_db_connection():
    return psycopg2.connect(
        dbname="pocc",
        user="bmkg"
    )

def extract_daily_data(target_date_str):
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    
    # 1. Predictions in window
    cur.execute("""
        SELECT station, timestamp, probability, confidence, uncertainty, 
               magnitude, azimuth, latency_ms, model_version, created_at
        FROM predictions
        WHERE created_at::date = %s
        ORDER BY created_at ASC
    """, (target_date_str,))
    predictions = [dict(r) for r in cur.fetchall()]
    
    # 2. Events in window
    cur.execute("""
        SELECT event_id, state, stations, fused_probability, peak_probability, 
               n_stations, created_at, updated_at
        FROM events
        WHERE created_at::date = %s
        ORDER BY created_at ASC
    """, (target_date_str,))
    events = [dict(r) for r in cur.fetchall()]
    
    # 3. Warnings in window
    cur.execute("""
        SELECT warning_id, event_id, level, probability, state, stations, reason, issued_at
        FROM warnings
        WHERE issued_at::date = %s
        ORDER BY issued_at ASC
    """, (target_date_str,))
    warnings = [dict(r) for r in cur.fetchall()]
    
    # 4. BMKG Ground Truth in window
    cur.execute("""
        SELECT id, bmkg_event_id, event_time_utc, latitude, longitude, 
               depth_km, magnitude, region, potensi, dirasakan
        FROM bmkg_earthquakes
        WHERE event_time_utc::date = %s
        ORDER BY event_time_utc ASC
    """, (target_date_str,))
    bmkg_events = [dict(r) for r in cur.fetchall()]
    
    cur.close()
    conn.close()
    
    return {
        "predictions": predictions,
        "events": events,
        "warnings": warnings,
        "bmkg_events": bmkg_events
    }

def extract_monthly_data(year_month_str):
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    
    cur.execute("""
        SELECT station, timestamp, probability, latency_ms, created_at
        FROM predictions
        WHERE to_char(created_at, 'YYYY-MM') = %s
        ORDER BY created_at ASC
    """, (year_month_str,))
    predictions = [dict(r) for r in cur.fetchall()]
    
    cur.execute("""
        SELECT event_id, state, stations, fused_probability, peak_probability, n_stations, created_at
        FROM events
        WHERE to_char(created_at, 'YYYY-MM') = %s
        ORDER BY created_at ASC
    """, (year_month_str,))
    events = [dict(r) for r in cur.fetchall()]
    
    cur.execute("""
        SELECT id, bmkg_event_id, event_time_utc, latitude, longitude, depth_km, magnitude, region
        FROM bmkg_earthquakes
        WHERE to_char(event_time_utc, 'YYYY-MM') = %s
        ORDER BY event_time_utc ASC
    """, (year_month_str,))
    bmkg_events = [dict(r) for r in cur.fetchall()]
    
    cur.close()
    conn.close()
    
    return {
        "predictions": predictions,
        "events": events,
        "bmkg_events": bmkg_events
    }
