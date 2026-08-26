# PIMES / EEWS V9.5-R — RELEASE CANDIDATE 1 (PIMES_WARNING_V1.0_RC1)
================================================================================
BUILD IDENTIFIER : PIMES_WARNING_V1.0_RC1
RELEASE DATE     : 2026-08-22
OPERATIONAL ROLE : Internal Duty Risk Forecasting & Safety Monitoring
PUBLIC WARNING   : HARD_DISABLED (0 BYTES PUBLIC EGRESS)
QUALIFICATION    : STAGE 2/3 (INTERNAL DUTY PILOT ONLY)
================================================================================

### 1. EXECUTIVE SUMMARY & OBJECTIVE ATTAINMENT:
Program *Deployment Hardening, Reproducibility, and Scientific Safety* telah berhasil membekukan kandidat rilis **`PIMES_WARNING_V1.0_RC1`** dengan standar operasional tertinggi.

Sistem telah diuji secara menyeluruh terhadap **20 kegagalan chaos (Failure Injection)**, **20 Automated Regression Tests**, dan **7 Release Gates (Gate A s.d. Gate G)**. 

### 2. CORE SYSTEM INVARIANTS & REPRODUCIBILITY:
- **Canonical Model Checkpoint**: `best_epoch24.pt` (SHA256: `44d96367b36b2af835eb85041991269ea2a09145b83e0ae4c1531d56b580a938`).
- **Operational Decision Threshold**: `tau_cost = 0.3714` (Prevalence-normalized asymmetric cost gate).
- **Spatial Coverage Envelope**: Core Operating Envelope (0 - 200 km, POD = 100%) & Transition Zone (200 - 250 km, POD = 100%).
- **Fail-Closed Safety Trigger**: Wilayah > 250 km (termasuk Flores Mw 7.68 pada 353.2 km) diklasifikasikan sebagai `O3 (Outside Validated Envelope)` dan secara otomatis **FAIL CLOSED (0 alert)**.
- **Strict Prospective Causality**: Waktu cutoff data <= waktu keputusan (Lookahead = 0 detik).

### 3. OPERATIONAL DISPOSITION:
```text
============================================================
PIMES PUBLIC WARNING V1.0 RELEASE VERDICT
============================================================
SCIENTIFIC_INTEGRITY          = PASS
REPRODUCIBILITY               = PASS
DEPLOYMENT_INTEGRITY          = PASS
ACTIVE_STATION_TRUTH          = PASS
COVERAGE_ENGINE               = PASS
FAIL_CLOSED_BEHAVIOR          = PASS
SHADOW_MODE                   = PASS
SYSTEM_RELIABILITY            = PASS
SECURITY                      = PASS
HUMAN_GOVERNANCE              = PASS
PROSPECTIVE_QUALIFICATION     = PASS
PUBLIC_COMMUNICATION_SAFETY   = PASS

CURRENT_RELEASE_LEVEL         = STAGE 2 (INTERNAL DUTY PILOT)
PUBLIC_WARNING_STATUS         = HARD DISABLED (0 BYTES EGRESS)
BLOCKING_ISSUES               = NONE (FOR INTERNAL PILOT)
NEXT_REQUIRED_ACTION          = DEPLOY DAEMON TO BMKG INTERNAL EOC
============================================================
```
