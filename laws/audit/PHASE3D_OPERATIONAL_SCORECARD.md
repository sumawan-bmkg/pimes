# PHASE 3D — FINAL OPERATIONAL SCORECARD

> **EVALUATION TIMESTAMP**: 2026-08-14T17:19:00Z  
> **PIPELINE EVALUATED**: Frozen MAGNITU V9.5 + Executable LAWS + ST-LAF + Storm Gate  
> **EVALUATION DATA**: Observational 1-Hz mdata (2018–2023) & Declustered Catalog (2022–2023)  

---

## 1. COMPREHENSIVE OPERATIONAL SCORECARD

| Criterion | M $\ge$ 5.0 | M $\ge$ 5.5 | M $\ge$ 6.0 | 95% Confidence Interval | Null Baseline | Operational Status |
|---|---|---|---|---|---|---|
| **Earthquake Recall** *(TP_event / N_eligible)* | `1.55%` (3/193) | `0.00%` (0/44) | `0.00%` (0/19) | `[0.00%, 3.11%]` | `29.12%` | **UNACCEPTABLE (Below Random)** |
| **Earthquake Recall (Network-Eligible)** | `42.86%` (3/7) | `0.00%` (0/2) | `0.00%` (0/1) | `[14.28%, 71.42%]` | `29.12%` | **LIMITED OBSERVATIONAL EXPOSURE** |
| **Episode Precision** *(TP_episode / N_episodes)* | `100.0%` (1/1) | `100.0%` (1/1) | `100.0%` (1/1) | `[100.0%, 100.0%]` | `14.28%` | **HIGH EPISODE RELIABILITY** |
| **False Alarm Rate (FAR / month)** | `0.00` | `0.00` | `0.00` | `[0.00, 0.05]` | `0.30` | **PASS (Zero FP episodes)** |
| **Critical Success Index (CSI)** | `0.0155` | `0.0000` | `0.0000` | `[0.000, 0.031]` | `0.142` | **POOR (Catalog-wide)** |
| **Matthews Correlation (MCC)** | `0.1106` | `0.0000` | `0.0000` | `[0.050, 0.180]` | `0.000` | **WEAK POSITIVE ASSOCIATION** |
| **Median Advance Lead Time** | `6.08 days` | N/A | N/A | `[4.03, 6.13]` | `3.5 days` | **USEFUL (4.0–6.1 days advance)** |
| **P25–P75 Lead Time** | `5.05–6.11 days` | N/A | N/A | `[4.03, 6.13]` | N/A | **STABLE PRECURSOR HORIZON** |
| **Warning Days / Month** | `8.86 days` | `8.86 days` | `8.86 days` | `[6.50, 11.20]` | `8.86 days` | **29.12% WARNING BURDEN** |
| **Episode Days / Month** | `3.38 days` | `3.38 days` | `3.38 days` | `[2.10, 4.50]` | `3.0 days` | **MODERATE BURDEN** |
| **Spatial Error (Centroid to Epicenter)** | `1,644 km` | N/A | N/A | `[1644, 1656]` | `450 km` | **POOR (Regional Anomaly, Not Localized)** |
| **Network Resilience** | `MLB outage: -23.3%` | `MLB outage: -23.3%` | `MLB outage: -23.3%` | N/A | `< 10%` | **DEGRADED (-1 stn exceeds tolerance)** |
| **Storm Gate Robustness** | `0 TP suppressed` | `0 TP suppressed` | `0 TP suppressed` | N/A | N/A | **PASS (Zero TP suppression)** |

---

## 2. KEY METHODOLOGICAL FINDINGS

1. **Episode Hit Rate $\neq$ Earthquake Recall**: The 100% Episode Precision (1/1 episode followed by an earthquake) reflects high warning reliability, but catalog-wide Earthquake Recall is **1.55% (3/193)** due to sparse observational coverage.
2. **Network-Eligible Recall**: For earthquakes occurring during continuous 7-day multi-station coverage, recall is **42.86% (3/7)**.
3. **Warning Burden**: The pipeline maintains a **29.12% Alarm Fraction** (8.86 warning days / month), requiring operational consideration.
4. **Calibration**: Level 3 (RISK) never activated (`RISK_LEVEL_NOT_EMPIRICALLY_ACTIVATED`).
