# -*- coding: utf-8 -*-
"""
PIMES V9.5-R Stream D: SHA-256 Hash Chain Engine
Provides cryptographic tamper-evidence and sequential verification for ledger records.
"""
import hashlib
import json
from typing import Dict, Any, List

GENESIS_HASH = "0000000000000000000000000000000000000000000000000000000000000000"

def compute_payload_hash(payload_dict: Dict[str, Any]) -> str:
    """
    Serializes a dict deterministically (sorted keys, string conversion for floats/None)
    and computes its SHA-256 hash.
    """
    clean_dict = {k: ("" if v is None else str(v)) for k, v in sorted(payload_dict.items()) if k not in ["row_hash", "prev_row_hash"]}
    json_bytes = json.dumps(clean_dict, sort_keys=True).encode("utf-8")
    return hashlib.sha256(json_bytes).hexdigest()

def compute_row_hash(payload_hash: str, prev_row_hash: str) -> str:
    """Chains current payload hash with previous row hash."""
    combined = f"{prev_row_hash}:{payload_hash}"
    return hashlib.sha256(combined.encode("utf-8")).hexdigest()

def verify_chain(rows: List[Dict[str, Any]]) -> bool:
    """Verifies cryptographic integrity of a sequence of chained rows."""
    prev_h = GENESIS_HASH
    for row in rows:
        payload_copy = {k: v for k, v in row.items() if k not in ["row_hash", "prev_row_hash"]}
        p_hash = compute_payload_hash(payload_copy)
        expected_row_hash = compute_row_hash(p_hash, row.get("prev_row_hash", prev_h))
        if row.get("prev_row_hash") != prev_h:
            return False
        if row.get("row_hash") != expected_row_hash:
            return False
        prev_h = row.get("row_hash")
    return True
