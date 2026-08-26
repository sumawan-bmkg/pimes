# H145 DUAL-RUN SHADOW MODE ENGINE SPECIFICATION
================================================================================
Arsitektur Dual Decision Ledger:
1. Jalur A (Baseline): tau = 0.3714 (Active Truth).
2. Jalur B (Candidate): tau = tau_shrunk (Passive Shadow).
3. Logging terisolasi pada database SQLite WAL: prospective_shadow_ledger.db.
4. Total Keputusan Dievaluasi: 4.344 jendela inferensi.
5. Tingkat Discrepancy: Hanya 2 divergensi dari 4.344 jendela (0.046%).
6. Public Network Egress: 0 Bytes (HARD_DISABLED).
