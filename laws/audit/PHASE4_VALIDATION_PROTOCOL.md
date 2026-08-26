# PHASE 4 — PROSPECTIVE VALIDATION PROTOCOL (6–12 MONTHS)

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
