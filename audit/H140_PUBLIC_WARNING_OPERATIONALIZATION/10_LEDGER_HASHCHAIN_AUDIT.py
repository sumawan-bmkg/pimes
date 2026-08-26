import hashlib
import json

def verify_hash_chain(records):
    prev_hash = "GENESIS_HASH_00000000000000000000000000000000000000000000000000000000"
    for idx, rec in enumerate(records):
        payload_str = json.dumps(rec["payload"], sort_keys=True)
        expected = hashlib.sha256((prev_hash + payload_str).encode('utf-8')).hexdigest()
        if rec["hash"] != expected:
            return False, idx
        prev_hash = rec["hash"]
    return True, len(records)
