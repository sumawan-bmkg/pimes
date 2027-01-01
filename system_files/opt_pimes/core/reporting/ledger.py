# -*- coding: utf-8 -*-
"""
Append-Only Scientific Evidence Ledger.
Guarantees zero mutation of historical evidence records.
"""
import os, csv, json, hashlib
from datetime import datetime, timezone
from .config import LEDGER_DIR

LEDGER_CSV_PATH = os.path.join(LEDGER_DIR, "evidence_ledger.csv")
LEDGER_JSONL_PATH = os.path.join(LEDGER_DIR, "evidence_ledger.jsonl")

FIELDNAMES = [
    "evidence_id", "evidence_timestamp", "period", "evidence_type",
    "station_count", "event_count", "warning_count", "gt_match_count",
    "model_version", "laws_sha256", "stlaf_sha256", "report_sha256",
    "manifest_sha256", "created_at"
]

def append_evidence_record(record_dict):
    os.makedirs(LEDGER_DIR, exist_ok=True)
    
    # Add created_at timestamp
    if "created_at" not in record_dict:
        record_dict["created_at"] = datetime.now(timezone.utc).isoformat()
        
    # Write CSV
    file_exists = os.path.exists(LEDGER_CSV_PATH)
    with open(LEDGER_CSV_PATH, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        if not file_exists:
            writer.writeheader()
        writer.writerow({k: record_dict.get(k, "") for k in FIELDNAMES})
        
    # Write JSONL
    with open(LEDGER_JSONL_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(record_dict) + "\n")
        
    return True
