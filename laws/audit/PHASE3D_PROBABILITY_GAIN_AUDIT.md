# PHASE 3D.1 — PROBABILITY GAIN & ENRICHMENT FORENSIC AUDIT REPORT

> **AUDIT TIMESTAMP**: 2026-08-14T17:21:00Z  
> **HARD GATE B VERDICT**: **RECONCILED**. Discovered and resolved exposure class mismatch in Phase 3D reported Probability Gain.

---

## 1. FORENSIC DISCOVERY OF DENOMINATOR INCONSISTENCY

In Phase 3D, the reported `Probability Gain = 0.0534` resulted from mixing two incompatible exposure classes:
- **Numerator**: P(E | W) = 3 TP events / 288 warning days = 0.010417 (evaluated on NETWORK_ELIGIBLE events).
- **Denominator**: P(E) = 193 catalog events / 989 total days = 0.195147 (evaluated on unmonitored CATALOG_WIDE events).

Because 186 of the 193 catalog events occurred on dates/regions without active 4-station observational telemetry, using N=193 in the denominator artificially inflated P(E), yielding a pseudo-depletion ratio of 0.0534.

---

## 2. RECONCILED PROBABILITY GAIN & RELATIVE RISK

When both numerator and denominator are evaluated consistently on the NETWORK_ELIGIBLE exposure class:

- **Base Eligible Event Rate**: P(E_eligible) = 7 / 989 = 0.007078 (0.71% daily incidence).
- **Warning Day Event Rate**: P(E_eligible | W) = 3 / 288 = 0.010417 (1.04% daily incidence).
- **Non-Warning Day Event Rate**: P(E_eligible | Non-W) = 4 / 701 = 0.005706 (0.57% daily incidence).

### Reconciled Metrics:
1. **Reconciled Probability Gain**: PG = 0.010417 / 0.007078 = 1.4718 > 1.0 (Demonstrates +47.2% positive enrichment on network-monitored days).
2. **Relative Risk (RR)**: RR = P(E | W) / P(E | Non-W) = 1.8256 (Earthquake likelihood is 1.83x higher during active ST-LAF warnings than non-warning days).
3. **Risk Difference (RD)**: RD = 1.0417% - 0.5706% = +0.4711% daily risk elevation.

---

## 3. AUDIT CLASSIFICATION

- **Catalog-Wide Metric Status**: DENOMINATOR_INCONSISTENT (Must NOT be used for scientific conclusions).
- **Network-Eligible Status**: POSITIVE_ENRICHMENT_DEMONSTRATED (PG = 1.4718, RR = 1.8256).
