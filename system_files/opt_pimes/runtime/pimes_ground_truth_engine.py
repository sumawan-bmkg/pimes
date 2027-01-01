#!/usr/bin/env python3
# ══════════════════════════════════════════════════════════════════
# PIMES V9.5 — BMKG GROUND TRUTH COLLECTOR & MATCHING ENGINE
# ══════════════════════════════════════════════════════════════════
import os, sys, json, hashlib, urllib.request, math, time, uuid
from datetime import datetime, timezone, timedelta
import psycopg2
from psycopg2.extras import RealDictCursor

BMKG_ENDPOINTS = [
    ("https://data.bmkg.go.id/DataMKG/TEWS/gempaterkini.json", "GEMPA_TERKINI_M5"),
    ("https://data.bmkg.go.id/DataMKG/TEWS/autogempa.json", "AUTO_GEMPA"),
    ("https://data.bmkg.go.id/DataMKG/TEWS/gempadirasakan.json", "GEMPA_DIRASAKAN")
]

# Canonical Station Catalog for Centroid Calculations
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

# Matching Configuration
MATCHING_CONFIG = {
    "min_lead_time_sec": 0,                # Warning precedes earthquake
    "max_lead_time_days": 14,              # Observation window: 14 days
    "spatial_radius_km": 500.0,            # 500 km spatial tolerance
    "min_magnitude": 4.0,                  # Minimum M4.0
    "matching_rule_version": "PIMES_GT_RULE_V1"
}

def haversine(lat1, lon1, lat2, lon2):
    R = 6371.0 # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def parse_iso_datetime(dt_str):
    if not dt_str:
        return None
    try:
        # Handles ISO 8601 like 2026-09-02T00:04:55+00:00 or 2026-09-02T00:04:55Z
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc)
    except Exception:
        pass
    return None

def parse_coordinates(coord_str, lintang_str, bujur_str):
    lat = None
    lon = None
    if coord_str and "," in coord_str:
        parts = coord_str.split(",")
        try:
            lat = float(parts[0].strip())
            lon = float(parts[1].strip())
            return lat, lon
        except Exception:
            pass
    if lintang_str and bujur_str:
        try:
            l_val = float(lintang_str.replace("LS", "").replace("LU", "").strip())
            if "LS" in lintang_str:
                l_val = -l_val
            b_val = float(bujur_str.replace("BT", "").replace("BB", "").strip())
            if "BB" in bujur_str:
                b_val = -b_val
            return l_val, b_val
        except Exception:
            pass
    return lat, lon

def collect_bmkg_earthquakes(conn):
    cur = conn.cursor()
    total_retrieved = 0
    total_inserted = 0
    total_deduped = 0
    
    for url, label in BMKG_ENDPOINTS:
        job_id = f"GT-JOB-{int(time.time())}-{uuid.uuid4().hex[:6]}"
        t0 = time.time()
        http_status = 0
        raw_payload = b""
        
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "PIMES-V9.5-GroundTruthCollector/1.0 (BMKG Operational)"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                http_status = resp.status
                raw_payload = resp.read()
        except Exception as e:
            print(f"[-] Failed fetching from {url}: {e}")
            cur.execute("""
                INSERT INTO ground_truth_provenance (job_id, endpoint_url, http_status, events_retrieved, events_inserted, events_deduplicated, payload_sha256, execution_latency_ms, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);
            """, (job_id, url, 500, 0, 0, 0, "ERROR", 0, "FAILED_NETWORK"))
            conn.commit()
            continue
            
        payload_hash = hashlib.sha256(raw_payload).hexdigest()
        latency_ms = round((time.time() - t0) * 1000.0, 2)
        
        try:
            data = json.loads(raw_payload.decode('utf-8'))
            infogempa = data.get("Infogempa", {})
            raw_gempa = infogempa.get("gempa", [])
            if isinstance(raw_gempa, dict):
                raw_gempa = [raw_gempa]
        except Exception as e:
            print(f"[-] JSON parse error from {url}: {e}")
            continue
            
        job_inserted = 0
        job_dedup = 0
        
        for item in raw_gempa:
            dt_utc = parse_iso_datetime(item.get("DateTime"))
            if not dt_utc:
                continue
            lat, lon = parse_coordinates(item.get("Coordinates"), item.get("Lintang"), item.get("Bujur"))
            if lat is None or lon is None:
                continue
                
            try:
                mag = float(item.get("Magnitude", 0))
            except Exception:
                mag = 0.0
                
            depth_str = str(item.get("Kedalaman", "0")).replace("km", "").strip()
            try:
                depth_km = float(depth_str)
            except Exception:
                depth_km = 0.0
                
            region = item.get("Wilayah", "")
            potensi = item.get("Potensi", "")
            dirasakan = item.get("Dirasakan", "")
            
            # Deterministic Fingerprint
            fp_str = f"{dt_utc.isoformat()}_{lat:.2f}_{lon:.2f}_{depth_km:.1f}_{mag:.1f}"
            fingerprint = hashlib.sha256(fp_str.encode()).hexdigest()[:24]
            event_id = f"BMKG-{dt_utc.strftime('%Y%m%d%H%M%S')}-{fingerprint[:6]}"
            
            cur.execute("""
                INSERT INTO bmkg_earthquakes (
                    bmkg_event_id, fingerprint, event_time_utc, latitude, longitude,
                    depth_km, magnitude, region, potensi, dirasakan, source_url, raw_payload_hash
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (fingerprint) DO UPDATE SET
                    updated_at = NOW(),
                    potensi = EXCLUDED.potensi,
                    dirasakan = EXCLUDED.dirasakan
                RETURNING (xmax = 0) AS is_inserted;
            """, (event_id, fingerprint, dt_utc, lat, lon, depth_km, mag, region, potensi, dirasakan, url, payload_hash))
            
            res = cur.fetchone()
            if res and res[0]:
                job_inserted += 1
            else:
                job_dedup += 1
                
        total_retrieved += len(raw_gempa)
        total_inserted += job_inserted
        total_deduped += job_dedup
        
        cur.execute("""
            INSERT INTO ground_truth_provenance (
                job_id, endpoint_url, http_status, events_retrieved, events_inserted,
                events_deduplicated, payload_sha256, execution_latency_ms, status
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);
        """, (job_id, url, http_status, len(raw_gempa), job_inserted, job_dedup, payload_hash, latency_ms, "SUCCESS"))
        conn.commit()
        
    cur.close()
    print(f"[+] BMKG Ingestion Finished: Retrieved={total_retrieved}, Inserted={total_inserted}, Deduplicated={total_deduped}")
    return total_inserted

def run_matching_engine(conn):
    cur = conn.cursor(cursor_factory=RealDictCursor)
    now_utc = datetime.now(timezone.utc)
    
    # 1. Fetch all warnings from pocc
    cur.execute("""
        SELECT warning_id, event_id, level, probability, state, stations, issued_at 
        FROM warnings ORDER BY issued_at DESC;
    """)
    warnings = cur.fetchall()
    
    print(f"[-] Running Ground Truth Matching on {len(warnings)} warning(s)...")
    
    for w in warnings:
        w_id = w["warning_id"]
        ev_id = w["event_id"]
        w_time = w["issued_at"]
        if w_time.tzinfo is None:
            w_time = w_time.replace(tzinfo=timezone.utc)
            
        w_prob = float(w["probability"])
        stations_raw = w["stations"]
        
        # Calculate Warning Spatial Centroid from Warning Stations
        lats = []
        lons = []
        if isinstance(stations_raw, list):
            stn_list = stations_raw
        else:
            stn_list = [s.strip() for s in str(stations_raw).replace("{","").replace("}","").split(",") if s.strip()]
            
        for s in stn_list:
            if s in STATION_COORDS:
                lats.append(STATION_COORDS[s]["lat"])
                lons.append(STATION_COORDS[s]["lon"])
                
        if lats and lons:
            w_lat = sum(lats) / len(lats)
            w_lon = sum(lons) / len(lons)
        else:
            w_lat = -7.5
            w_lon = 110.0 # Default Java centroid
            
        # Observation Window: w_time <= eq_time <= w_time + 14 days
        window_end = w_time + timedelta(days=MATCHING_CONFIG["max_lead_time_days"])
        is_window_active = (now_utc < window_end)
        
        # Query Candidates
        cur.execute("""
            SELECT id, bmkg_event_id, event_time_utc, latitude, longitude, depth_km, magnitude, region
            FROM bmkg_earthquakes
            WHERE event_time_utc >= %s AND event_time_utc <= %s AND magnitude >= %s
            ORDER BY event_time_utc ASC;
        """, (w_time, window_end, MATCHING_CONFIG["min_magnitude"]))
        
        candidates = cur.fetchall()
        
        # Filter by spatial radius
        matched_candidates = []
        for c in candidates:
            c_time = c["event_time_utc"]
            if c_time.tzinfo is None:
                c_time = c_time.replace(tzinfo=timezone.utc)
            dist_km = haversine(w_lat, w_lon, float(c["latitude"]), float(c["longitude"]))
            lead_sec = (c_time - w_time).total_seconds()
            
            if dist_km <= MATCHING_CONFIG["spatial_radius_km"] and lead_sec >= MATCHING_CONFIG["min_lead_time_sec"]:
                matched_candidates.append({
                    "eq": c,
                    "dist_km": round(dist_km, 2),
                    "lead_sec": round(lead_sec, 2)
                })
                
        # Determine Match Status
        match_status = "PENDING"
        best_candidate = None
        
        if len(matched_candidates) == 1:
            match_status = "MATCHED"
            best_candidate = matched_candidates[0]
        elif len(matched_candidates) > 1:
            # Rank closest by spatial distance
            matched_candidates.sort(key=lambda x: x["dist_km"])
            match_status = "MATCHED"
            best_candidate = matched_candidates[0]
        else:
            if is_window_active:
                match_status = "PENDING"
            else:
                match_status = "UNMATCHED"
                
        # Build Evidence Hash
        ev_raw = f"{w_id}_{ev_id}_{w_time.isoformat()}_{match_status}_{best_candidate['eq']['bmkg_event_id'] if best_candidate else 'NONE'}"
        ev_hash = hashlib.sha256(ev_raw.encode()).hexdigest()
        
        cur.execute("""
            INSERT INTO warning_ground_truth_matches (
                warning_id, event_id, bmkg_event_id, bmkg_earthquake_id, warning_time_utc,
                earthquake_time_utc, lead_time_seconds, distance_km, warning_probability,
                earthquake_magnitude, earthquake_depth_km, match_status, matching_rule_version,
                evidence_hash, notes
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (warning_id, bmkg_event_id) DO UPDATE SET match_status = EXCLUDED.match_status, evaluated_at = NOW();
        """, (
            w_id, ev_id,
            best_candidate["eq"]["bmkg_event_id"] if best_candidate else None,
            best_candidate["eq"]["id"] if best_candidate else None,
            w_time,
            best_candidate["eq"]["event_time_utc"] if best_candidate else None,
            best_candidate["lead_sec"] if best_candidate else None,
            best_candidate["dist_km"] if best_candidate else None,
            w_prob,
            float(best_candidate["eq"]["magnitude"]) if best_candidate else None,
            float(best_candidate["eq"]["depth_km"]) if best_candidate else None,
            match_status,
            MATCHING_CONFIG["matching_rule_version"],
            ev_hash,
            f"Evaluated against BMKG Official TEWS catalog with {MATCHING_CONFIG['spatial_radius_km']}km radius & {MATCHING_CONFIG['max_lead_time_days']}d window."
        ))
        conn.commit()
        
    cur.close()
    print("[+] Ground Truth Matching Engine Evaluation Completed.")

def main():
    conn = psycopg2.connect("dbname=pocc user=bmkg connect_timeout=10")
    collect_bmkg_earthquakes(conn)
    run_matching_engine(conn)
    conn.close()

if __name__ == "__main__":
    main()
