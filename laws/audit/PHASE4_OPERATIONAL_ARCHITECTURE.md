# PHASE 4 — OPERATIONAL SYSTEM ARCHITECTURE

> **MODE**: PROSPECTIVE SHADOW TELEMETRY (`PUBLIC_WARNING_STATE = DISABLED`)  
> **DEPLOYMENT TARGET**: Production Ubuntu Server  

---

## 1. END-TO-END DATA FLOW DIAGRAM

```text
BMKG LIVE RAW ULF (1-Hz)
          │
          ▼
4.1 LIVE DATA PROVENANCE GATE ──(Unverified)──► STATUS = DATA_PROVENANCE_UNVERIFIED
          │
          ▼
4.2 MODEL INTEGRITY GATE (SHA256 Startup Verification)
          │
          ▼
4.3 PREPROCESSING INTEGRITY GATE ──► CWT Scalograms [H, Z, log10(Z/H)]
          │
          ▼
V9.5 INFERENCE ENGINE ──► MODEL_STATE (MODEL_OK / MODEL_UNAVAILABLE / MODEL_CHECKSUM_FAIL)
          │
          ▼
4.7 LAWS STATE MACHINE ──► WARNING_STATE (L0_QUIET / L1_LOW / L2_ELEVATED / L3_RISK)
          │
          ▼
4.8 ST-LAF SPATIAL CONSENSUS ENGINE (Spatio-Temporal Anomaly Fusion)
          │
          ▼
4.9 STORM GATE ──► Geomagnetic Suppression Check (Kp > 4.0 or Dst < -30.0)
          │
          ▼
4.10 NETWORK AVAILABILITY CLASSIFIER ──► OPERATIONAL_ELIGIBILITY (FULL / DEGRADED / MINIMUM / INSUFFICIENT)
          │
          ▼
4.11 FAILURE-SAFE ENGINE ──► Deterministic Fallback & Logging
          │
          ▼
4.5 TAMPER-EVIDENT HASH-CHAIN GENERATOR (H_i = SHA256(H_{i-1} || record_i))
          │
          ▼
4.4 POSTGRESQL OPERATIONAL TELEMETRY STORE (phase4_telemetry)
          │
          ▼
4.12 FASTAPI READ-ONLY TELEMETRY API (/health, /provenance/latest, /integrity/status, /metrics)
          │
          ▼
4.14 & 4.15 DAILY & WEEKLY REPORT GENERATORS
```
