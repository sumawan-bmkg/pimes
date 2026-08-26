# REKOMENDASI TATA KELOLA RILIS OPERASIONAL H141
================================================================================
Berdasarkan bukti forensik empiris dan matematis:
1. **Ambang Batas Operasional**: Tetap di-lock secara permanen pada `tau_cost = 0.3714`. Dilarang keras melakukan threshold tuning untuk mengejar deteksi gempa di luar jangkauan sensor.
2. **Mitigasi Celah Observabilitas**: Celah Laut Flores hanya boleh diselesaikan melalui penambahan stasiun fisik di daratan Flores (Labuan Bajo & Ende), bukan dengan manipulasi software.
3. **Public Warning**: Tetap `HARD_DISABLED (0 Bytes Egress)` hingga stasiun fisik terpasang dan pilot internal selesai.
