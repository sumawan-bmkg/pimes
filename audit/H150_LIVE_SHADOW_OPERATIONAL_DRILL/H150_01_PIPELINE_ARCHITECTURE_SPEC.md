# H150 REAL-TIME LIVE SHADOW PIPELINE SPECIFICATION
================================================================================
Arsitektur Pipeline Inferensi Real-Time PIMES V9.5-R:
1. Ingestion: 24 Canonical BMKG Magnetometer Stations (1 Hz telemetry streaming).
2. Preprocessing: PC3/ULF Wavelet Scalogram generation on sliding hourly windows.
3. Observability Classifier: Real-time D_ACTIVE computation & Regime allocation.
4. Dual Inference Engine:
   - Baseline Path: tau_global = 0.3714 (Active Master).
   - Shadow Path: tau_regime (Observability Dynamic Champion).
5. Logging: Immutable SQLite WAL ledger (live_shadow_decision_ledger.db).
6. Authorization: 3-Seismologist Multi-Sig EOC Desk for Level 4 dissemination.
7. Public Network Egress: HARD_DISABLED (0 Bytes).
