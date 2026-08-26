# H142 SHADOW MODE DEPLOYMENT SPECIFICATION
================================================================================
Arsitektur Shadow Mode:
1. Engine inferensi menghitung skor global tau = 0.3714 (Active Truth) dan skor kandidat regional (Passive Shadow).
2. Setiap perbedaan keputusan (disagreement) dicatat dalam ledger SQLite WAL terisolasi.
3. Operator dan Duty Seismologist di EOC BMKG melakukan review mingguan terhadap log divergensi.
4. Egress jaringan publik tetap di-hard-disable (0 Bytes Egress).
