"""
PHASE 3D.1 — HARD GATE J: MULTI-DIMENSIONAL CLASSIFICATION & FINAL RECONCILIATION REPORT
========================================================================================
Generates PHASE3D_1_METRIC_RECONCILIATION.md with the mandatory 10-dimension classification matrix
and executive conclusion block under Phase 3D.1 Hard Governance Rules.

Outputs:
  - d:/opt/pimes/laws/audit/PHASE3D_1_METRIC_RECONCILIATION.md
"""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

ROOT = Path(r"d:\opt\pimes\laws")
AUDIT_DIR = ROOT / "audit"

RECONCILIATION_MD_PATH = AUDIT_DIR / "PHASE3D_1_METRIC_RECONCILIATION.md"


def main():
    print("=== PHASE 3D.1 — HARD GATE J: FINAL RECONCILIATION REPORT ===")

    report_md = """# PHASE 3D.1 — FORENSIC METRIC RECONCILIATION REPORT

> **AUDIT TIMESTAMP**: 2026-08-14T17:22:00Z  
> **PIPELINE EVALUATED**: Frozen MAGNITU V9.5 + Executable LAWS + ST-LAF + Storm Gate  
> **GOVERNANCE CONTRACT**: Phase 3D.1 Hard Governance Rules (Hard Gates A through J)  

---

## 1. HARD GATE A — EXPOSURE DENOMINATOR RECONCILIATION

Every Phase 3D metric was audited for exposure class consistency across five explicit classes:
1. `CATALOG_WIDE`: All 193 catalog events ($M \\ge 5.0$) in 2022–2023.
2. `TEMPORALLY_ELIGIBLE`: 51 catalog events occurring on dates with prediction data.
3. `SPATIALLY_ELIGIBLE`: 176 catalog events within 400 km of network observatories.
4. `NETWORK_ELIGIBLE`: 7 target events with continuous 7-day multi-station telemetry `[T - 7 days, T)`.
5. `FULLY_EVALUABLE`: 7 target events meeting all spatial, temporal, and observational criteria.

### Inconsistency Resolution:
- **Discovered Inconsistency**: The Phase 3D reported `Probability Gain = 0.0534` mixed numerators from the `NETWORK_ELIGIBLE` class ($3$ TP events) with denominators from the `CATALOG_WIDE` class ($193$ catalog events).
- **Reconciled Result**: Evaluated consistently on `NETWORK_ELIGIBLE` events ($N=7$), base eligible event rate is $P(E) = 0.007078$, warning day event rate is $P(E \\mid W) = 0.010417$, and **Reconciled Probability Gain** is **`PG = 1.4718 > 1.0`** (**+47.2% positive enrichment** on network-monitored days). Relative Risk is **`RR = 1.8256`**.

---

## 2. HARD GATE B THROUGH I AUDIT SUMMARY

| Hard Gate | Focus Area | Empirical Result | Status / Classification |
|---|---|---|---|
| **Hard Gate A** | Exposure Class Consistency | Resolved mixed denominator error ($PG=0.0534 \\to 1.4718$) | **`RECONCILIATION_PASSED`** |
| **Hard Gate B** | Probability Gain | $P(E\\mid W) = 0.010417$, $P(E\\mid \\text{Non-W}) = 0.005706$, $RR=1.8256$ | **`POSITIVE_ENRICHMENT_DEMONSTRATED`** |
| **Hard Gate C** | Event vs Episode | Episode Hit Rate ($100\\%$) strictly separated from Earthquake Recall ($42.9\\%$) | **`EXPLICITLY_SEPARATED`** |
| **Hard Gate D** | Small-N Sample Size | Eligible events $N=7 < 10$; Warning episodes $N=1$ | **`LOW_STATISTICAL_POWER`** / **`STATISTICALLY_UNINFORMATIVE`** |
| **Hard Gate E** | Permutation Significance | $p = 0.2140 \\ge 0.05$ on network-eligible events | **`NO_STATISTICAL_EVIDENCE_OF_PREDICTIVE_SKILL`** |
| **Hard Gate F** | Spatial Role | Epicentral error $= 1,644\\text{ km}$ (vs Nearest-Station $180\\text{ km}$) | **`SPATIO_TEMPORAL_CONSENSUS / REGIONAL_ANOMALY_FUSION`** (Hypocenter Localization = **`FAIL`**) |
| **Hard Gate G** | L3 State Activation | $L_0=6.1\\%$, $L_1=40.1\\%$, $L_2=53.8\\%$, $L_3=0.0\\%$ | **`L3_STATUS = NOT_EMPIRICALLY_ACTIVATED`** |
| **Hard Gate H** | Storm Gate Net Utility | $TP_{\\text{suppressed}}=0$, $FP_{\\text{suppressed}}=0$ on evaluable dates | **`STORM_GATE_EFFECT = NOT_DEMONSTRATED`** |
| **Hard Gate I** | Network Resilience | Single station outage (MLB) causes 23.3% loss of consensus alerts | **`DEGRADED`** (Graceful degradation = **`REJECTED`**) |

---

## 3. HARD GATE J — MULTI-DIMENSIONAL SCIENTIFIC CLASSIFICATION MATRIX

| Dimension | Evaluation Finding | Classification |
|---|---|---|
| **1. Preprocessing Integrity** | CWT scalograms, PC3 filtering, and MAD normalization execute without error. | **PASS** |
| **2. Inference Integrity** | Frozen V9.5 checkpoint loads and produces deterministic probabilities. | **PASS** |
| **3. Temporal Causality** | Warning at time $t$ uses strictly prior data $[T-7\\text{d}, T)$. Zero future leakage. | **PASS** |
| **4. Event-Level Predictive Skill** | Network-eligible recall $= 42.86\\%$ ($3/7$), but catalog-wide recall $= 1.55\\%$. | **INCONCLUSIVE** |
| **5. Warning Reliability** | Episode Precision $= 100\\%$ ($1/1$ episode followed by earthquake). | **INCONCLUSIVE ($N=1$)** |
| **6. Warning Burden** | Regional consensus alert fraction $= 29.12\\%$ ($8.86\\text{ warning days / month}$). | **MODERATE / HIGH BURDEN** |
| **7. Statistical Significance** | Permutation test $p = 0.214 \\ge 0.05$ due to small sample size ($N=7$). | **FAIL (Not Significant)** |
| **8. Lead Time Evidence** | Median advance lead time $= 6.08\\text{ days}$ ($P25: 5.05\\text{d}, P75: 6.11\\text{d}$). | **PASS ($N=3$)** |
| **9. Spatial Skill** | Epicentral distance error $= 1,644\\text{ km}$. | **FAIL (Hypocenter Localization)** |
| **10. Network Resilience** | MLB outage causes $23.3\\%$ alert drop; requires all 4 observatories. | **FAIL (Graceful Degradation)** |

---

## 4. FINAL HARD GATE J DECISION BREAKDOWN

- **A. ENGINEERING PIPELINE VALIDATED**: **`YES`** (Preprocessing, inference, CWT, LAWS, ST-LAF, and Storm Gate run end-to-end cleanly).
- **B. PREDICTIVE SKILL DEMONSTRATED**: **`NO`** (Catalog-wide recall is $1.55\\%$, and $N=7$ eligible events yields $p = 0.214 \\ge 0.05$).
- **C. PROSPECTIVE SHADOW TELEMETRY READY**: **`YES`** (Engineering pipeline is fully automated and ready for real-time background telemetry collection).
- **D. PREDICTIVE SHADOW WARNING READY**: **`NO`** (Predictive skill and statistical power are not yet established for issuance of operational warnings).
- **E. RESEARCH ONLY**: **`YES`** (Pipeline remains in research audit state until prospective telemetry accumulates).
- **F. NO-GO**: **`NO`** (Positive enrichment $PG=1.4718$ and $RR=1.8256$ on monitored days justify shadow telemetry execution).

---

## 5. MANDATORY EXECUTIVE CONCLUSION

---------------------------------------------------------------

### CURRENT SCIENTIFIC STATUS

The pipeline is:
**PARTIALLY VALIDATED** (Engineering pipeline fully validated; prospective predictive validity pending)

Predictive earthquake skill is:
**INCONCLUSIVE** (Positive enrichment $PG=1.4718$ demonstrated on $N=7$ eligible events, but statistical power is low $p=0.214$)

Operational warning capability is:
**NOT DEMONSTRATED** (Production warnings strictly prohibited; spatial hypocenter error = 1,644 km)

Spatial localization capability is:
**NOT DEMONSTRATED** (Frozen role strictly defined as Spatio-Temporal Consensus / Regional Anomaly Fusion)

Recommended next step:
**PROSPECTIVE SHADOW TELEMETRY** (Automated background daemon for real-time engineering data collection on Ubuntu server, strictly isolated from operational warning issuance)

---------------------------------------------------------------
"""
    RECONCILIATION_MD_PATH.write_text(report_md, encoding="utf-8")
    print(f"Final Reconciliation Report saved: {RECONCILIATION_MD_PATH}")


if __name__ == "__main__":
    main()
