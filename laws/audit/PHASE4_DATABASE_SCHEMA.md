# PHASE 4 — POSTGRESQL & SQLITE DATABASE SCHEMA

> **STATUS**: OPERATIONAL STORE CREATED  
> **ENGINE**: PostgreSQL (Production) / SQLite (`phase4_telemetry.db`)  
> **TAMPER PROTECTION**: SHA256 Hash Chain ($H_i = \text{{SHA256}}(H_{{i-1}} \parallel \text{{canonical}}(\text{{record}}_i))$)

---

## 1. TABLE `phase4_inference_telemetry`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Monotonic record ID |
| `observation_time_utc` | TEXT ($T_{\text{obs}}$) | NOT NULL | Observation timestamp |
| `inference_time_utc` | TEXT ($T_{\text{inference}}$) | NOT NULL | Pipeline execution timestamp |
| `ingestion_time_utc` | TEXT ($T_{\text{ingestion}}$) | NOT NULL | Database insertion timestamp |
| `station` | TEXT | NOT NULL | Observatory code (MLB, SCN, YOG, SBG) |
| `model_version` | TEXT | NOT NULL | Frozen model identifier |
| `model_sha256` | TEXT | NOT NULL | Checksum of `v95_pimes_optA.pth` |
| `laws_probability` | REAL | NOT NULL | Detection probability |
| `laws_level` | INTEGER | NOT NULL | LAWS level ($0..3$) |
| `stlaf_state` | TEXT | NOT NULL | Regional consensus state |
| `network_status` | TEXT | NOT NULL | Network state (`FULL`, `DEGRADED`, `MINIMUM`, `INSUFFICIENT`) |
| `model_state` | TEXT | NOT NULL | `MODEL_OK`, `MODEL_UNAVAILABLE`, `MODEL_CHECKSUM_FAIL` |
| `warning_state` | TEXT | NOT NULL | `L0_QUIET`, `L1_LOW`, `L2_ELEVATED`, `L3_RISK` |
| `operational_eligibility` | TEXT | NOT NULL | `ELIGIBLE`, `DEGRADED`, `MINIMUM`, `INSUFFICIENT` |
| `public_warning_state` | TEXT | NOT NULL DEFAULT 'DISABLED' | HARD BLOCKED |
| `previous_hash` | TEXT | NOT NULL | Hash of record $i-1$ |
| `record_hash` | TEXT | NOT NULL | Node hash $H_i$ |
