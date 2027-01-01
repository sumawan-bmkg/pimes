# Laporan Lengkap Komprehensif: Investigasi 53 Event Gempa, 346 Anomali Prekursor & Mutasi Idempoten (PIMES V9.5-R)

**Target Sistem:** PIMES V9.5-R (Basis Data `pocc` pada host `bmkg@10.20.229.43`, direktori `/opt/pimes`)  
**Lokasi Arsip Disertasi:** `/opt/pimes/disertasi/laporan_lengkap_53_event_pimes.md`  
**Lampiran Terkait:**
1. `/opt/pimes/disertasi/analisis_53_event_gempa.md` (Analisis geofisika & profiling statistik 53 event / 346 anomali)
2. `/opt/pimes/disertasi/daftar_53_event_dan_anomali.md` (Daftar lengkap 53 `bmkg_event_id` unik & ringkasan anomali)
3. `/opt/pimes/disertasi/analisa_lengkap_53_gempa_evidence_stasiun.md` (Inventarisasi kolom sensor & evidence stasiun aktual)
4. `/opt/pimes/disertasi/rekap_mutasi_backfill_53_event.md` (Rekap eksekusi backfill Opsi B1 & verifikasi probabilitas pasca-mutasi)
5. `/opt/pimes/disertasi/ringkasan_53_event_gempa.csv` (Dataset tabular 53 event dengan 20 fitur metrik)
6. `/opt/pimes/disertasi/evidence_stasiun_53_event.csv` (Dataset detail 346 anomali & partisipasi stasiun)

---

## 1. Ringkasan Eksekutif & Ruang Lingkup Evaluasi [FAKTA TERVERIFIKASI]

Evaluasi ini menginvestigasi secara tuntas penyebab selisih kandidat *warning* pada rentang menengah probabilitas prekursor hingga penyelesaian integrasi relasionalnya:
- **Kriteria Anomali:** `0.60 <= p_peak < 0.65`, `quorum >= 4`, `gt_lead_time_hours > 0`, `gt_match_status = 'CANONICAL_BMKG_GT'`.
- **Total Populasi Anomali:** Tepat **346 baris anomali**.
- **Total Event Gempa Tautan:** Tepat **53 `bmkg_event_id` unik**.

### 1.1 Profil 53 Event Gempa BMKG (`public.bmkg_earthquakes`) [FAKTA TERVERIFIKASI]
- **Kelengkapan Data:** 53 dari 53 event (100%) terindeks lengkap di `public.bmkg_earthquakes` (0 `NULL` pada `event_time_utc`, `latitude`, `longitude`, `depth_km`, `magnitude`, `region`, `potensi`).
- **Rentang Magnitudo:** **Mw 4.52 s.d. Mw 7.60** (Rata-rata: **Mw 5.20**).
- **Rentang Kedalaman:** **6.00 km s.d. 145.00 km** (Rata-rata: **13.85 km**; 51 event / 96,2% berpusat dangkal $\le 10$ km).
- **Rentang Waktu Kejadian:** **2026-01-08 19:16:15+07** s.d. **2026-09-14 17:58:04+07**.
- **Format Identifikasi Event BMKG:**
  - `EQ-20YY-NNNNN` (Katalog Nasional / `merge2026.csv`): **45 event** (menaungi **268 anomali**).
  - `BMKG-20YYMMDD...` (TEWS Realtime API): **8 event** (menaungi **78 anomali**).

### 1.2 Profil 346 Baris Anomali Prekursor (`public.anomaly_registry`) [FAKTA TERVERIFIKASI]
- **Sebaran Waktu Peringatan Awal (`gt_lead_time_hours`):**
  - `< 24 Jam`: **21 anomali** (min 1.99 jam, rerata 10.81 jam).
  - `24 – 48 Jam`: **26 anomali** (rerata 36.10 jam).
  - `48 – 72 Jam`: **24 anomali** (rerata 59.56 jam).
  - `72 Jam – 7 Hari`: **85 anomali** (rerata 122.02 jam).
  - `$\ge$ 7 Hari`: **190 anomali** (54,9%, maksimum 335.10 jam / ~14 hari).
- **Sebaran Konsensus Stasiun (`quorum`):**
  - `Quorum = 4`: **295 anomali** (85,3%).
  - `Quorum 5 – 9`: **22 anomali**.
  - `Quorum 10 – 19`: **14 anomali**.
  - `Quorum 20 – 29`: **13 anomali** (puncak: quorum 27 pada `BMKG-20260914105804-baee22`).
  - `Quorum $\ge$ 30`: **2 anomali** (puncak: quorum 36 pada `BMKG-20260914014208-6c77b0`).
- **Cakupan Ground Truth (`public.pimes_gt_event_coverage`):**
  - **47 event (282 anomali)** tercatat resmi dengan `has_prior_warning = false` (belum pernah mendapat *warning* formal sebelumnya).
  - **6 event (64 anomali)** berasal dari pemantauan terkini September 2026 yang belum terindeks di batch retrospektif V1.

---

## 2. Sorotan Kasus Ilmiah & Evidence Jaringan Stasiun [FAKTA TERVERIFIKASI]

### 2.1 Sorotan Kasus Utama
1. **Gempa Bitung Mw 7.60 (`EQ-2026-00911`):** Terjadi 2026-04-01 22:48:14+07 (kedalaman 10,00 km, 129 km Tenggara Bitung-Sulut). Memiliki **11 anomali prekursor** dengan $p_{peak}$ hingga **0.6498**, `quorum = 4`, lead time **3.8 – 315.8 jam (13,2 hari)**, stasiun terdekat **`TNT`** (131,3 km), serta kontributor **`GTO, LWK, PLU, TNT`**.
2. **Kerapatan Anomali Tertinggi (`BMKG-20260914105804-baee22`, Mw 6.20):** Terjadi 2026-09-14 17:58:04+07 (kedalaman 145,00 km, 42 km TimurLaut Pulau Doi-Malut). Memiliki **21 anomali**, konsensus hingga **quorum = 27**, lead time **322.2 – 335.0 jam**, stasiun terdekat **`TNT`** (206,2 km), kontributor mencakup **`TNT, SKB, GTO`**.
3. **Konsensus Stasiun Ekstrem (`BMKG-20260914014208-6c77b0`, Mw 5.20):** Terjadi 2026-09-14 08:42:08+07 (kedalaman 10,00 km, 156 km Tenggara Malang-Jatim). Memiliki **19 anomali**, konsensus tertinggi sistem mencapai **quorum = 36**, lead time **313.0 – 313.8 jam**, stasiun terdekat **`TRT`** (203,2 km), kontributor mencakup **`TRT, SRO, LWK, LUT`**.

### 2.2 Evidence Jaringan Stasiun Aktual (`public.anomaly_registry`)
- **Kolom aktual penyimpan evidence stasiun:** `nearest_station`, `nearest_station_distance_km`, `distance_class` (seluruh 346 baris tercatat `<=100KM`), `station_count_available`, `station_count_valid`, `station_count_contributing` (masing-masing rentang **4 – 36**, rerata **5.4**), `contributing_station_codes`, dan `quorum` (**4 – 36**, rerata **5.4**).
- **10 Stasiun Terdekat (`nearest_station`):** `TNT` (107 anomali / 17 event), `TRT` (50 / 6), `LPS` (49 / 9), `CLP` (48 / 7), `PLU` (33 / 4), `SKB` (29 / 3), `GTO` (19 / 2), `LWK` (7 / 4), `ALR` (3 / 1), dan `YOG` (1 / 1).

---

## 3. Riwayat Rekonsiliasi, Temuan Anomali & Mutasi Idempoten Opsi B1

### 3.1 Akar Masalah & Temuan Awal [TEMUAN/ANOMALI]
1. **Kesenjangan Format ID Event:** Tabel `public.events` sebelumnya hanya memuat format internal `EVT-XXXXXXXX`, sedangkan katalog BMKG memakai format `EQ-20*` dan `BMKG-20*`. Karena `public.warnings.event_id` memiliki foreign key `warnings_event_id_fkey` ke `public.events(event_id)`, 346 anomali belum dapat diterbitkan sebelum 53 event rujukannya ada di `public.events`.
2. **Hasil Eksekusi Awal Opsi A (Pre-Backfill):** Transaksi idempoten awal menghasilkan `INSERT 0 0` (total `public.warnings` tetap **29 baris**) karena hanya 2 event yang saat itu cocok langsung dan keduanya sudah memiliki warning aktif (`level = 'M0'`, `state = 'NEW'`).

### 3.2 Eksekusi Idempoten Opsi B1 & Verifikasi Pasca-Mutasi [FAKTA TERVERIFIKASI]
1. **Backfill `public.events` (`BEGIN ... COMMIT`):** Menyisipkan **53 event** unik dengan `event_id = bmkg_event_id` dan `state = 'HISTORICAL'` (`ON CONFLICT (event_id) DO NOTHING`). Total baris `public.events` meningkat dari **2.306 menjadi 2.359 baris (+53)**.
2. **Penerbitan `public.warnings` (`BEGIN ... COMMIT`):** Menyisipkan **53 baris** (`WRN-<bmkg_event_id>`, `level = 'WARNING'`, `state = 'HISTORICAL'`). Total baris `public.warnings` meningkat dari **29 menjadi 82 baris (+53)**, mencakup 100% kandidat terkait (0 event/anomali belum ter-cover).
3. **Sebaran Nilai `probability` & `peak_probability` / `fused_probability`:**
   - **53 baris backfill (`WRN-EQ-%` / `WRN-BMKG-%`):** `probability` berada pada rentang **0.644 – 0.6499** (rata-rata **0.6491**, 21 nilai unik), cocok 1:1 dengan `peak_probability` & `fused_probability` pada 53 event `HISTORICAL` di `public.events`.
   - **Klarifikasi Nilai `0.75`:** Nilai `probability = 0.75` pada `public.warnings` **bukan** berasal dari 53 warning backfill, melainkan milik record historis terpisah **`WRN_HIST_20260901_0901001`** (`event_id = NULL`, `state = 'HISTORICAL'`, `probability = 0.75`), serta 1 baris `UPDATED` (`0.75`) dan rentang `NEW`/`WRN-RETRO-%` (`0.6214` – `0.7913`).
4. **Integritas Foreign Key & Runtime:**
   - `warnings_event_id_fkey`: **0 orphan non-null** (100% intact).
   - `/opt/pimes/laws/runtime/notification_dispatcher.py` baris ke-48 tetap: `payload = {"chat_id": channel_id, "text": tg_text, "parse_mode": "HTML"}` dan lulus `py_compile`.
   - Ambang `quorum >= 4` tetap dipertahankan.

---

## 4. Item Tertunda & Tindakan Manual Operator [BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]

1. **Penanganan Orphan Warning `WRN_HIST_20260901_0901001`:** Record ini (`event_id = NULL`, `level = 'WARNING'`, `probability = 0.75`, `state = 'HISTORICAL'`) telah ditindaklanjuti dan dihapus pada tahap rekonsiliasi lanjutan (lihat Bagian 5).
2. **Pemeliharaan Layanan & Konfigurasi:** Perintah `SELECT pg_reload_conf();` dan `sudo systemctl restart pimes-web.service` tetap menjadi kewenangan manual operator berwenang apabila diperlukan *reload* konfigurasi PostgreSQL / *restart* `systemd` dengan hak `sudo`.

---

## 5. Addendum Rekonsiliasi & Integrasi Dashboard Case Analysis (2026-12-01) [FAKTA TERVERIFIKASI]

1. **Penghapusan Orphan `WRN_HIST_20260901_0901001` & Stabilisasi `public.warnings`:** Total baris `public.warnings` pasca-pembersihan tercatat stabil **81 baris** (`3 M0/NEW`, `77 WARNING/HISTORICAL`, `1 WARNING/UPDATED`; `WRN_HIST_20260901_0901001 = 0`; `0` orphan `event_id`).
2. **Sinkronisasi ke `public.case_analysis` & Dashboard `https://pimes.online/case-analysis`:** Seluruh **81 baris** `public.warnings` (**53** baris *backfill* pada `analysis_date = 2026-11-30` dengan `events.created_at` asal kejadian pada `2026-01-08` s.d. `2026-09-14` yang cocok `53/53` terhadap tanggal `bmkg_earthquakes.event_time_utc`, dan **28** baris lainnya) bersama **13** baris eksisting/historis tanpa `warning_id` (total **94 baris** pada **32 `analysis_date` unik** atau **76 `event_date` asal kejadian unik** per WIB) telah terintegrasi pada endpoint *read-only* `/api/v2/case-analysis/cases` dan `/api/v2/case-analysis/{case_id}` (termasuk penautan `public.events`, total **2.488 baris** pada audit `2026-12-01 10:53:20+07:00`). Rincian pemetaan `analysis_date` vs `event_date` tersedia pada [tabel/case_analysis_event_date_distribution.csv](./tabel/case_analysis_event_date_distribution.csv), [tabel/case_analysis_event_date_mapping.csv](./tabel/case_analysis_event_date_mapping.csv), dan [eviden/event_date_summary.txt](./eviden/event_date_summary.txt).
3. **Rujukan Utama Terbaru:** Pembahasan lengkap arsitektur, perbaikan *frontend/backend*, serta metrik `spatiotemporal_coherence.py` tersedia pada [laporan_lengkap_disertasi.md](./laporan_lengkap_disertasi.md) dan [MANIFES_EVIDEN_DISERTASI.md](./MANIFES_EVIDEN_DISERTASI.md).
