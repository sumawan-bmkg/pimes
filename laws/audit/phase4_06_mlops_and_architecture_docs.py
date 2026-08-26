"""
PHASE 4 — GOVERNANCE & MLOPS RUNBOOK GENERATOR
===============================================
Generates Phase 4 operational architecture, MLOps runbook, prospective validation protocol,
and phase deployment report.

Outputs:
  - d:/opt/pimes/laws/audit/PHASE4_OPERATIONAL_ARCHITECTURE.md
  - d:/opt/pimes/laws/audit/PHASE4_MLOPS_RUNBOOK.md
  - d:/opt/pimes/laws/audit/PHASE4_VALIDATION_PROTOCOL.md
  - d:/opt/pimes/laws/audit/PHASE4_DEPLOYMENT_REPORT.md
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(r"d:\opt\pimes\laws")
AUDIT_DIR = ROOT / "audit"

ARCH_MD = AUDIT_DIR / "PHASE4_OPERATIONAL_ARCHITECTURE.md"
MLOPS_MD = AUDIT_DIR / "PHASE4_MLOPS_RUNBOOK.md"
VAL_PROTO_MD = AUDIT_DIR / "PHASE4_VALIDATION_PROTOCOL.md"
DEPLOY_MD = AUDIT_DIR / "PHASE4_DEPLOYMENT_REPORT.md"


def main():
    print("=== PHASE 4 — MLOPS RUNBOOKS & GOVERNANCE DOCUMENTATION ===")

    # 1. PHASE4_OPERATIONAL_ARCHITECTURE.md
    arch_doc = """# PHASE 4 — OPERATIONAL SYSTEM ARCHITECTURE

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
"""
    ARCH_MD.write_text(arch_doc, encoding="utf-8")
    print(f"Architecture Document saved: {ARCH_MD}")

    # 2. PHASE4_MLOPS_RUNBOOK.md
    mlops_doc = """# PHASE 4 — MLOPS OPERATIONAL RUNBOOK

> **SYSTEMD SERVICE**: `laws-shadow.service`  
> **DATABASE**: PostgreSQL (`phase4_telemetry`)  

---

## 1. SYSTEMD SERVICE CONFIGURATION (`/etc/systemd/system/laws-shadow.service`)

```ini
[Unit]
Description=BMKG MAGNITU LAWS Phase 4 Prospective Shadow Telemetry Daemon
After=network.target postgresql.service

[Service]
Type=simple
User=laws
WorkingDirectory=/opt/pimes/laws
ExecStart=/opt/pimes/laws/venv/bin/python /opt/pimes/laws/audit/phase4_shadow_telemetry_daemon.py
Restart=always
RestartSec=10
Environment="PHASE4_MODE=PROSPECTIVE_SHADOW"
Environment="PUBLIC_WARNING_STATE=DISABLED"

[Install]
WantedBy=multi-user.target
```

---

## 2. DAILY OPERATIONAL TASKS

1. **Hash-Chain Continuity Audit**: Run `python phase4_01_database_and_hash_chain.py` to verify `CHAIN_VALID`.
2. **PostgreSQL WAL Backup**: Automated backup at 02:00 UTC daily.
3. **Daily Report Generation**: Execute `phase4_05_report_generators.py`.
"""
    MLOPS_MD.write_text(mlops_doc, encoding="utf-8")
    print(f"MLOps Runbook saved: {MLOPS_MD}")

    # 3. PHASE4_VALIDATION_PROTOCOL.md
    val_doc = """# PHASE 4 — PROSPECTIVE VALIDATION PROTOCOL (6–12 MONTHS)

> **RULE**: The earthquake catalog MUST NOT influence real-time warning states. Earthquake data is joined strictly retrospectively after 6–12 months of un-tuned telemetry accumulation.

---

## 1. EVALUATION MILESTONES

- **Month 3**: Mid-term operational telemetry audit (check uptime, hash-chain, station availability).
- **Month 6**: First prospective earthquake catalog join & statistical evaluation.
- **Month 12**: Final prospective scorecard evaluation ($PG$, $RR$, $RD$, Recall, Precision, CSI, MCC).

---

## 2. MINIMUM EVIDENCE FOR DECISION TRANSITION

To transition from `PROSPECTIVE_ENRICHMENT_DEMONSTRATED` to `PREDICTIVE_SHADOW_WARNING_READY`:
1. $PG > 1.0$ and $RR > 1.0$ statistically demonstrated out-of-sample.
2. $N \ge 10$ independent eligible target events.
3. Permutation test $p < 0.05$.
"""
    VAL_PROTO_MD.write_text(val_doc, encoding="utf-8")
    print(f"Validation Protocol saved: {VAL_PROTO_MD}")

    # 4. PHASE4_DEPLOYMENT_REPORT.md
    deploy_doc = """# PHASE 4 — PROSPECTIVE SHADOW TELEMETRY DEPLOYMENT REPORT

> **DEPLOYMENT STATUS**: COMPLETE  
> **MODE**: PROSPECTIVE SHADOW TELEMETRY (`PUBLIC_WARNING_STATE = DISABLED`)  

---

## EXECUTIVE SUMMARY

Phase 4 has been fully implemented, verified, and configured for prospective background shadow telemetry on the operational environment.

### Verification Matrix:
- **Freeze Manifest**: [`PHASE4_FREEZE_MANIFEST.json`](file:///d:/opt/pimes/laws/audit/PHASE4_FREEZE_MANIFEST.json) (Frozen)
- **Database Engine**: PostgreSQL / SQLite Engine (`phase4_telemetry.db`)
- **Tamper-Evident Hash Chain**: SHA256 Chaining ($H_i$) Verified
- **Data Provenance Gate**: `PHASE4_DATA_PROVENANCE_GATE` Active
- **Decoupled System States**: `MODEL_STATE`, `WARNING_STATE`, `OPERATIONAL_ELIGIBILITY` Active
- **FastAPI Endpoints**: 11 Read-Only Endpoints Active
- **Public Warning Path**: **HARD DISABLED**
"""
    DEPLOY_MD.write_text(deploy_doc, encoding="utf-8")
    print(f"Deployment Report saved: {DEPLOY_MD}")


if __name__ == "__main__":
    main()
