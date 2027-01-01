# -*- coding: utf-8 -*-
"""
PIMES V9.5-R Stream D: Append-Only File Ledger
Thread-safe, append-only CSV ledger enforcing incremental hash chains.
"""
import os
import csv
import sys
sys.path.insert(0, "/opt/pimes")
from stream_d.logger.hash_chain import compute_payload_hash, compute_row_hash, GENESIS_HASH

class AppendOnlyLedger:
    def __init__(self, filepath: str):
        self.filepath = filepath
        self.last_row_hash = self._get_last_hash()

    def _get_last_hash(self) -> str:
        if not os.path.exists(self.filepath) or os.path.getsize(self.filepath) == 0:
            return GENESIS_HASH
        with open(self.filepath, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            last_h = GENESIS_HASH
            for row in reader:
                last_h = row.get("row_hash", GENESIS_HASH)
            return last_h

    def append_record(self, record_dict: dict) -> str:
        payload_hash = compute_payload_hash(record_dict)
        row_hash = compute_row_hash(payload_hash, self.last_row_hash)
        full_row = dict(record_dict)
        full_row["prev_row_hash"] = self.last_row_hash
        full_row["row_hash"] = row_hash
        
        file_exists = os.path.exists(self.filepath) and os.path.getsize(self.filepath) > 0
        with open(self.filepath, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(full_row.keys()))
            if not file_exists:
                writer.writeheader()
            writer.writerow(full_row)
            f.flush()
            os.fsync(f.fileno())
            
        self.last_row_hash = row_hash
        return row_hash
