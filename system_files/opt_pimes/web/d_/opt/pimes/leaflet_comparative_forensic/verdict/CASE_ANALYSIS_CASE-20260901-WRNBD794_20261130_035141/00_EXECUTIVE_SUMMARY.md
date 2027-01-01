# PIMES V9.5-R CASE FORENSIC AUDIT REPORT
**Case ID:** `CASE-20260901-WRNBD794`  
**Date:** `2026-09-01`  
**Scope:** `FULL_NETWORK`  
**M0 Decision State:** `FORMAL_WARNING` (Formal Warning: `True`)  
**Rule-Based Verdict:** `FORMAL_WARNING_GT_MATCHED`  
**Generated At:** `2026-11-30T03:51:42.045266+00:00`  

---

## 1. Executive Synopsis
This forensic case evaluation document captures the multi-station geomagnetic observations, AI feature embeddings (LAWS V9.5), spatial activity indexing (ST-LAF V1), multi-station Bayesian fusion, sovereign M0 warning gate evaluation, and shadow OAF telemetry for Case `CASE-20260901-WRNBD794`.

## 2. Frozen Scientific Core Lineage
- **LAWS Model ONNX SHA-256:** `57085b6850a87d74361177d1142e3d4f6865d5c835e27b9e9776292e7b8da818` (BIT-EXACT FROZEN)
- **ST-LAF Engine SHA-256:** `4b28193b21be66745344f1d1cbd10258fcc079996b811432cd2ee61db52389e9` (BIT-EXACT FROZEN)
- **Station Registry SHA-256:** `a5c7fdc56608527c446b16844b5afcc261dec8284d6cd4611d3c5fef65ed3324` (CANONICAL 13 ACTIVE PHYSICAL)
- **Seismicity Priors SHA-256:** `2dfd6133086a93f322db1a396fe1566d1771e4a5bed972ad5090db8b1ad89015` (BMKG_SEISMICITY_KDE_V1)

## 3. Mandatory Claim Boundaries
1. **Decision Support:** PIMES measures geomagnetic precursor signals. It does **NOT** provide deterministic earthquake predictions.
2. **Authority:** M0 is the **SOLE PRODUCTION WARNING AUTHORITY**. OAF holds **ZERO WARNING AUTHORITY** (Shadow-only).
3. **Operational Scores:** `P_fused` (0.6468) and `P_peak` (0.7500) are operational decision metrics, not calibrated earthquake probabilities.
4. **Ground Truth:** Spatio-temporal correspondence with BMKG earthquake catalogs does **NOT** prove causal precursor linkage.
