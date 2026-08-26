# ACTIVE STATION TRUTH STATE MACHINE & SNAPSHOT POLICY
================================================================================
Setiap siklus inferensi real-time harus menentukan status stasiun secara deterministik:
1. STATION_REGISTERED: Terdaftar dalam 24 stasiun kanonik BMKG.
2. STATION_CONNECTED: Paket data diterima dalam 300 detik terakhir.
3. STATION_QC_PASS: Tidak ada data clipping, missing fraction < 5%, 0 sensor drift.
4. STATION_INCLUDED_IN_TENSOR: Hanya node dengan status QC_PASS yang masuk dalam graf inferensi.

ATURAN KRITIS:
- Nilai D_ACTIVE wajib dihitung hanya dari stasiun dengan STATION_INCLUDED_IN_TENSOR = TRUE.
- Stasiun non-aktif tidak boleh diinterpolasi secara buatan.
- Jika tidak ada stasiun aktif <= 250 km dari target gempa, sistem otomatis menetapkan status O3 (Outside Validated Envelope) dan FAIL CLOSED.
