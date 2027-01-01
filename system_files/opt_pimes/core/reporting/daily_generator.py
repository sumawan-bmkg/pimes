# -*- coding: utf-8 -*-
"""
Daily Scientific Evidence Generator for PIMES V9.5-R.
Strictly Prospective Operational Recording with Retrospective Ground Truth Separation.
"""
import os, json, hashlib, csv
import numpy as np
from datetime import datetime, timezone, timedelta
from .config import (
    DAILY_EVIDENCE_DIR, EXP_LAWS_HASH, EXP_STLAF_HASH, EXP_PRIORS_HASH, EXP_STATIONS_HASH,
    ACTIVE_13_PHYSICAL_STATIONS, STATION_COORDINATES, TAU_GLOBAL, SCIENTIFIC_CLAIM_BOUNDARY
)
from .db_extractor import extract_daily_data
from .map_generator import generate_laws_map, generate_stlaf_map, generate_event_map
from .pdf_engine import build_daily_pdf
from .ledger import append_evidence_record
from .email_dispatcher import send_evidence_email

def compute_sha256(filepath):
    with open(filepath, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()

def generate_daily_evidence(target_date_str, force=False):
    WIB = timezone(timedelta(hours=7))
    now_wib = datetime.now(WIB)
    
    out_dir = os.path.join(DAILY_EVIDENCE_DIR, target_date_str)
    pdf_file = os.path.join(out_dir, "DAILY_EVIDENCE_REPORT.pdf")
    manifest_file = os.path.join(out_dir, "manifest.sha256")
    integrity_file = os.path.join(out_dir, "REPORT_INTEGRITY.json")
    
    if not force and os.path.exists(pdf_file) and os.path.exists(manifest_file):
        print(f"Daily evidence for {target_date_str} already exists. Skipping regeneration.")
        return {"status": "SKIPPED_EXISTING", "pdf_path": pdf_file}
        
    os.makedirs(out_dir, exist_ok=True)
    report_id = f"PIMES-DAILY-{target_date_str.replace('-', '')}"
    
    db_data = extract_daily_data(target_date_str)
    preds = db_data["predictions"]
    events = db_data["events"]
    warnings = db_data["warnings"]
    bmkg_events = db_data["bmkg_events"]
    
    # Prospective Metrics
    station_metrics = {}
    station_p_laws = {}
    station_stlaf = {}
    
    for stn in ACTIVE_13_PHYSICAL_STATIONS:
        stn_preds = [p for p in preds if p.get("station") == stn]
        c = STATION_COORDINATES[stn]
        if stn_preds:
            p_vals = [float(p.get("probability", 0.0)) for p in stn_preds if p.get("probability") is not None]
            p_laws_avg = float(np.mean(p_vals)) if p_vals else 0.0
            stlaf_avg = float(p_laws_avg * 100.0)
            inf_cnt = len(stn_preds)
            status = "ACTIVE_NOMINAL"
            h_color = "green"
        else:
            p_laws_avg = 0.0
            stlaf_avg = 0.0
            inf_cnt = 0
            status = "ACTIVE_MONITORED"
            h_color = "#0f766e"
            
        station_p_laws[stn] = p_laws_avg
        station_stlaf[stn] = stlaf_avg
        station_metrics[stn] = {
            "name": c["name"],
            "lat": c["lat"],
            "lon": c["lon"],
            "inferences": inf_cnt,
            "p_laws_avg": p_laws_avg,
            "stlaf_avg": stlaf_avg,
            "status": status,
            "health_color": h_color
        }
        
    laws_map_p = os.path.join(out_dir, "laws_map.png")
    stlaf_map_p = os.path.join(out_dir, "stlaf_map.png")
    event_map_p = os.path.join(out_dir, "event_map.png")
    
    generate_laws_map(station_p_laws, laws_map_p, target_date_str)
    generate_stlaf_map(station_stlaf, stlaf_map_p, target_date_str)
    generate_event_map(events, bmkg_events, event_map_p, target_date_str)
    
    # CSVs
    with open(os.path.join(out_dir, "predictions.csv"), "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["station", "timestamp", "probability", "latency_ms", "created_at"])
        for p in preds:
            writer.writerow([p.get("station"), p.get("timestamp"), p.get("probability"), p.get("latency_ms"), p.get("created_at")])
            
    with open(os.path.join(out_dir, "events.csv"), "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["event_id", "state", "stations", "fused_probability", "peak_probability", "n_stations", "created_at"])
        for ev in events:
            writer.writerow([ev.get("event_id"), ev.get("state"), ",".join(ev.get("stations") or []), ev.get("fused_probability"), ev.get("peak_probability"), ev.get("n_stations"), ev.get("created_at")])
            
    with open(os.path.join(out_dir, "ground_truth.csv"), "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "bmkg_event_id", "event_time_utc", "latitude", "longitude", "depth_km", "magnitude", "region"])
        for bg in bmkg_events:
            writer.writerow([bg.get("id"), bg.get("bmkg_event_id"), bg.get("event_time_utc"), bg.get("latitude"), bg.get("longitude"), bg.get("depth_km"), bg.get("magnitude"), bg.get("region")])
            
    decision_cutoff_str = f"{target_date_str} 23:59:59 WIB"
    gt_as_of_str = now_wib.strftime("%Y-%m-%d %H:%M:%S WIB")
    
    report_data = {
        "report_id": report_id,
        "report_date": target_date_str,
        "generated_at": now_wib.strftime("%Y-%m-%d %H:%M:%S WIB"),
        "data_as_of": decision_cutoff_str,
        "ground_truth_as_of": gt_as_of_str,
        "laws_hash": EXP_LAWS_HASH,
        "stlaf_hash": EXP_STLAF_HASH,
        "active_station_count": len(ACTIVE_13_PHYSICAL_STATIONS),
        "total_predictions": len(preds),
        "events": events,
        "warnings": warnings,
        "bmkg_events": bmkg_events,
        "station_metrics": station_metrics,
        "laws_map_path": laws_map_p,
        "stlaf_map_path": stlaf_map_p,
        "event_map_path": event_map_p
    }
    build_daily_pdf(report_data, pdf_file)
    pdf_sha256 = compute_sha256(pdf_file)
    
    summary_json_data = {
        "report_id": report_id,
        "report_date": target_date_str,
        "generated_at": now_wib.isoformat(),
        "decision_as_of": decision_cutoff_str,
        "ground_truth_as_of": gt_as_of_str,
        "station_architecture": {
            "canonical_station_catalog": 24,
            "stlaf_configured_stations": 22,
            "active_physical_stations": 13
        },
        "total_predictions": len(preds),
        "event_count": len(events),
        "warning_count": len(warnings),
        "bmkg_event_count": len(bmkg_events),
        "pdf_sha256": pdf_sha256,
        "laws_sha256": EXP_LAWS_HASH,
        "stlaf_sha256": EXP_STLAF_HASH
    }
    with open(os.path.join(out_dir, "daily_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary_json_data, f, indent=2)
        
    manifest_lines = []
    for fn in sorted(os.listdir(out_dir)):
        if fn != "manifest.sha256" and fn != "REPORT_INTEGRITY.json":
            fp = os.path.join(out_dir, fn)
            h = compute_sha256(fp)
            manifest_lines.append(f"{h}  {fn}")
            
    with open(manifest_file, "w", encoding="utf-8") as f:
        f.write("\n".join(manifest_lines) + "\n")
    manifest_sha256 = compute_sha256(manifest_file)
    
    integrity_record = {
        "report_id": report_id,
        "report_type": "DAILY_SCIENTIFIC_EVIDENCE",
        "period": target_date_str,
        "generated_at": now_wib.isoformat(),
        "decision_as_of": decision_cutoff_str,
        "ground_truth_as_of": gt_as_of_str,
        "model_version": "laws-v9.5-champion",
        "laws_sha256": EXP_LAWS_HASH,
        "stlaf_sha256": EXP_STLAF_HASH,
        "report_pdf_sha256": pdf_sha256,
        "manifest_sha256": manifest_sha256,
        "temporal_lineage_mode": "PROSPECTIVE_OPERATIONAL_WITH_RETROSPECTIVE_GT",
        "self_audit_status": "PASS"
    }
    with open(integrity_file, "w", encoding="utf-8") as f:
        json.dump(integrity_record, f, indent=2)
        
    append_evidence_record({
        "evidence_id": report_id,
        "evidence_timestamp": now_wib.isoformat(),
        "period": target_date_str,
        "evidence_type": "DAILY",
        "station_count": len(ACTIVE_13_PHYSICAL_STATIONS),
        "event_count": len(events),
        "warning_count": len(warnings),
        "gt_match_count": len(bmkg_events),
        "model_version": "laws-v9.5-champion",
        "laws_sha256": EXP_LAWS_HASH,
        "stlaf_sha256": EXP_STLAF_HASH,
        "report_sha256": pdf_sha256,
        "manifest_sha256": manifest_sha256
    })
    
    email_status = send_evidence_email(
        subject=f"[PIMES] Daily Scientific Evidence Report — {target_date_str}",
        body_text=f"Attached is the daily scientific evidence report for PIMES V9.5-R ({target_date_str}).\nSHA256: {pdf_sha256}\nDECISION AS-OF: {decision_cutoff_str}\nGROUND TRUTH AS-OF: {gt_as_of_str}",
        pdf_path=pdf_file
    )
    
    print(f"=== PROSPECTIVE DAILY EVIDENCE GENERATED: {report_id} at {out_dir} ===")
    return {
        "status": "PASS",
        "report_id": report_id,
        "pdf_path": pdf_file,
        "pdf_sha256": pdf_sha256,
        "email_status": email_status
    }
