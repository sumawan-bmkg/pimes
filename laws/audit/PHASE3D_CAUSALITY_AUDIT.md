# PHASE 3D — TEMPORAL CAUSALITY & ONE-TO-MANY MAPPING AUDIT REPORT

> **AUDIT TIMESTAMP**: 2026-08-14T17:18:00Z  
> **RULE ENFORCED**: Warning information at time t used ONLY data available at or before t. Precursor interval is strictly [T - 7 days, T). Post-event geomagnetic response is zero-credited.

---

## 1. TEMPORAL CAUSALITY VERIFICATION

- **Inference Time Alignment**: All daily predictions derived strictly from 00:00–23:59 UTC 1-Hz signal arrays.
- **Geomagnetic Indices**: Kp / Dst space weather indices evaluated synchronously per day without future lookahead.
- **Precursor Window Boundary**: Precursor window closed strictly at earthquake origin time T (`[T - 7 days, T)`). Post-event day T signals DO NOT count as precursor evidence.

---

## 2. EVENT-CENTRIC vs WARNING-CENTRIC SEPARATION

| Metric Category | Denominator | Total Evaluated (2022–2023) | True Positives (TP) | False Positives / Negatives | Rate |
|---|---|---|---|---|---|
| **Earthquake Event Detection (Recall)** | Total Target Earthquakes (M >= 5.0) | 193 | 3 | 190 (FN) | **Earthquake Recall: 1.55%** |
| **Warning Episode Reliability (Precision)** | Total Warning Episodes | 1 | 1 | 0 (FP) | **Episode Precision: 100.00%** |

---

## 3. AUDIT VERDICT

- **One-to-Many Safety**: Confirmed that 1 earthquake receives at most 1 TP_event credit, and 1 warning episode receives at most 1 TP_episode credit.
- **Causality Status**: **PASS** (Zero future data leakage detected).
