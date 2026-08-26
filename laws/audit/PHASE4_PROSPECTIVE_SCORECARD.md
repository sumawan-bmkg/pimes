# PHASE 4 — PROSPECTIVE OPERATIONAL SCORECARD

> **EVALUATION STATUS**: PROSPECTIVE DATA ACCUMULATION IN PROGRESS (Month 1 of 12)  
> **RULE**: All scientific metrics ($PG$, $RR$, Recall, Precision, CSI, MCC) are calculated *after* prospective observation period ends.

---

## 1. PROSPECTIVE KPI TRACKING MATRIX

| KPI Metric | Formula / Definition | Monitored Value (6–12m) | Target Requirement | Prospective Status |
|---|---|---|---|---|
| **Reconciled Probability Gain ($PG$)** | $P(E\mid W) / P(E_{\text{eligible}})$ | *Pending End of Window* | $> 1.0$ | **MONITORING** |
| **Relative Risk ($RR$)** | $P(E\mid W) / P(E\mid \text{Non-W})$ | *Pending End of Window* | $> 1.0$ | **MONITORING** |
| **Earthquake Recall ($M \ge 5.0$)** | $TP_{\text{event}} / N_{\text{eligible}}$ | *Pending End of Window* | $\ge 50\%$ | **MONITORING** |
| **Episode Precision** | $TP_{\text{episode}} / N_{\text{episodes}}$ | *Pending End of Window* | $\ge 50\%$ | **MONITORING** |
| **False Alarm Rate (FAR / month)** | $FP / \text{Month}$ | *Pending End of Window* | $< 1.0$ / month | **MONITORING** |
| **Warning Burden (Alarm Fraction)** | $\text{Warning Days} / \text{Total Days}$ | *Pending End of Window* | $< 30\%$ | **MONITORING** |
| **Tamper-Evident Hash Chain** | SHA256 Chain Verification | `CHAIN_VALID` | `CHAIN_VALID` | **PASS** |
