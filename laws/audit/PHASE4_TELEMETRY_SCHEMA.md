# PHASE 4 — TELEMETRY PAYLOAD SCHEMA & INTEGRITY AUDIT

> **RULE ENFORCED**: Every prospective inference must be immutably logged with SHA256 hash chaining.

---

## 1. CANONICAL RECORD PAYLOAD FIELDS

```json
{
  "observation_time_utc": "2026-08-14T00:00:00Z",
  "inference_time_utc": "2026-08-14T00:00:05Z",
  "ingestion_time_utc": "2026-08-14T00:00:06Z",
  "station": "MLB",
  "model_version": "MAGNITU_V9.5_FROZEN",
  "model_sha256": "44d96367b36b2af8...",
  "laws_probability": 0.6149,
  "laws_level": 2,
  "stlaf_state": "EXPANDING",
  "network_status": "FULL",
  "model_state": "MODEL_OK",
  "warning_state": "L2_ELEVATED",
  "operational_eligibility": "ELIGIBLE",
  "public_warning_state": "DISABLED",
  "previous_hash": "0000000000000000...",
  "record_hash": "a1b2c3d4..."
}
```
