# Laporan Investigasi Mendalam: 53 Event Gempa & 346 Kandidat Anomali (P_Peak 0.60 - 0.65)

**Lokasi Berkas:** `/opt/pimes/disertasi/analisis_53_event_gempa.md`  
**Lampiran Data:** `/opt/pimes/disertasi/ringkasan_53_event_gempa.csv`  
**Waktu Eksekusi:** 
Mon Nov 30 01:54:06 PM WIB 2026

---

## 1. Ringkasan Eksekutif & Ruang Lingkup

Investigasi ini mengevaluasi secara mendalam **53 `bmkg_event_id` unik** yang menaungi **346 baris anomali** pada basis data `pocc` dengan kriteria:
- Rentang probabilitas menengah: `0.60 <= p_peak < 0.65`
- Ambang konsensus stasiun: `quorum >= 4`
- Validitas waktu mitigasi: `gt_lead_time_hours > 0`
- Status pencocokan: `gt_match_status = 'CANONICAL_BMKG_GT'`
- Status relasional: Belum tercatat di `public.events` (sehingga belum terbit di `public.warnings`).

### Metrik Kunci [FAKTA TERVERIFIKASI]
- **Total Event Gempa BMKG Unik:** 53 event
- **Total Baris Anomali Terkait:** 346 baris anomali
- **Rentang Magnitudo:** Mw 4.52 s.d. Mw 7.60 (Rata-rata: Mw 5.20)
- **Rentang Kedalaman:** 6.00 km s.d. 145.00 km (Rata-rata: 13.85 km)
- **Rentang Waktu Kejadian:** 2026-01-08 19:16:15+07 s.d. 2026-09-14 17:58:04+07

---

## 2. Profil 53 Event Gempa (`public.bmkg_earthquakes`)

### 2.1 Distribusi Format Identifikasi Event [FAKTA TERVERIFIKASI]
                    format_id                     | jumlah_event | jumlah_anomali 
--------------------------------------------------+--------------+----------------
 EQ-20YY-NNNNN (Katalog Nasional / merge2026.csv) |           45 |            268
 BMKG-20YYMMDD... (TEWS Realtime API)             |            8 |             78
(2 rows)


### 2.2 Distribusi Magnitudo Gempa (Mw) [FAKTA TERVERIFIKASI]
        rentang_magnitudo        | jumlah_event | min_mw | max_mw | jumlah_anomali 
---------------------------------+--------------+--------+--------+----------------
 M4.5 - M4.9 (Menengah Rendah)   |           25 |   4.52 |   4.95 |            115
 M5.0 - M5.4 (Menengah)          |           15 |   5.10 |   5.49 |            100
 M5.5 - M5.9 (Kuat)              |            9 |   5.50 |   5.93 |             77
 M6.0 - M6.4 (Signifikan)        |            2 |   6.03 |   6.20 |             31
 M6.5 - M6.9 (Sangat Signifikan) |            1 |   6.75 |   6.75 |             12
 >= M7.0 (Besar / Destruktif)    |            1 |   7.60 |   7.60 |             11
(6 rows)


### 2.3 Distribusi Kedalaman Hiposenter [FAKTA TERVERIFIKASI]
      klasifikasi_kedalaman       | jumlah_event | min_depth_km | max_depth_km | jumlah_anomali 
----------------------------------+--------------+--------------+--------------+----------------
 Dangkal Sangat Rendah (<= 10 km) |           51 |         6.00 |        10.00 |            323
 Menengah (71 - 300 km)           |            2 |        86.00 |       145.00 |             23
(2 rows)


---

## 3. Profil 346 Baris Anomali Prekursor

### 3.1 Sebaran Waktu Peringatan Awal (\`gt_lead_time_hours\`) [FAKTA TERVERIFIKASI]
      rentang_lead_time       | jumlah_anomali | min_jam | max_jam | avg_jam 
------------------------------+----------------+---------+---------+---------
 < 24 Jam (< 1 Hari)          |             21 |    1.99 |   23.15 |   10.81
 24 - 48 Jam (1 - 2 Hari)     |             26 |   24.27 |   47.15 |   36.10
 48 - 72 Jam (2 - 3 Hari)     |             24 |   48.31 |   71.15 |   59.56
 72 Jam - 7 Hari (3 - 7 Hari) |             85 |   73.66 |  167.95 |  122.02
 >= 7 Hari (1 - 2 Minggu)     |            190 |  168.31 |  335.10 |  268.95
(5 rows)


### 3.2 Sebaran Konsensus Stasiun (\`quorum\`) [FAKTA TERVERIFIKASI]
          kategori_quorum          | jumlah_anomali | min_q | max_q 
-----------------------------------+----------------+-------+-------
 Quorum = 4 (Ambang Batas Minimum) |            295 |     4 |     4
 Quorum 5 - 9 (Sedang)             |             22 |     5 |     9
 Quorum 10 - 19 (Tinggi)           |             14 |    10 |    19
 Quorum 20 - 29 (Sangat Tinggi)    |             13 |    20 |    27
 Quorum >= 30 (Ekstrem)            |              2 |    32 |    36
(5 rows)


### 3.3 Status Cakupan Ground Truth (\`public.pimes_gt_event_coverage\`) [FAKTA TERVERIFIKASI]
        status_gt        | jumlah_event | jumlah_anomali | has_prior_warning_true | has_prior_warning_false 
-------------------------+--------------+----------------+------------------------+-------------------------
 Belum di GT Coverage    |            6 |             64 |                      0 |                       0
 Tercatat di GT Coverage |           47 |            282 |                      0 |                     282
(2 rows)


---

## 4. Sorotan Kasus Utama (Key Highlights)

### 4.1 Kasus Utama Gempa Besar: \`EQ-2026-00911\` (Mw 7.60) [FAKTA TERVERIFIKASI]
- **ID Event BMKG:** \`EQ-2026-00911\`
- **Waktu Kejadian (UTC):** 2026-04-01 22:48:14+07 (2026-04-01 15:48:14 UTC)
- **Parameter Gempa:** Magnitudo Mw 7.60, Kedalaman 10.00 km, Episentrum: 1.25°N, 126.27°E
- **Wilayah Terpapar:** 129 km Tenggara BITUNG-SULUT, Indonesia
- **Sumber Data:** BMKG Official TEWS API (Arsip Resmi National Catalog \`merge2026.csv\`)
- **Status Evaluasi Historis:** \`has_prior_warning = false\` (belum memiliki warning formal resmi sebelumnya).
- **Rincian Anomali Prekursor Terdeteksi:**
     anomaly_id     | p_peak | quorum | lead_time_jam | lead_time_hari | obs_start  |  obs_end   
--------------------+--------+--------+---------------+----------------+------------+------------
 ANM-FUS-ef5e0451ac | 0.6498 |      4 |         75.80 |           3.16 | 2026-03-29 | 2026-03-29
 ANM-FUS-7058915c79 | 0.6492 |      4 |        219.80 |           9.16 | 2026-03-23 | 2026-03-23
 ANM-FUS-97e18cbd85 | 0.6488 |      4 |         27.80 |           1.16 | 2026-03-31 | 2026-03-31
 ANM-FUS-b1ce598530 | 0.6487 |      4 |        315.80 |          13.16 | 2026-03-19 | 2026-03-19
 ANM-FUS-939f351761 | 0.6487 |      4 |          3.80 |           0.16 | 2026-04-01 | 2026-04-01
 ANM-FUS-7d42f05bd0 | 0.6486 |      4 |        291.80 |          12.16 | 2026-03-20 | 2026-03-20
 ANM-FUS-e3125993ac | 0.6485 |      4 |        147.80 |           6.16 | 2026-03-26 | 2026-03-26
 ANM-FUS-f49d609340 | 0.6470 |      4 |        267.80 |          11.16 | 2026-03-21 | 2026-03-21
 ANM-FUS-212ded92f4 | 0.6464 |      4 |        243.80 |          10.16 | 2026-03-22 | 2026-03-22
 ANM-FUS-a92f2733d0 | 0.6463 |      4 |        171.80 |           7.16 | 2026-03-25 | 2026-03-25
 ANM-FUS-cd38f02658 | 0.6451 |      4 |        123.80 |           5.16 | 2026-03-27 | 2026-03-27
(11 rows)


### 4.2 Top 10 Event dengan Magnitudo Tertinggi [FAKTA TERVERIFIKASI]
       bmkg_event_id        |  tanggal   |  mw  | depth_km |               wilayah               | jml_anomali | max_p_peak | max_quorum | max_lead_jam 
----------------------------+------------+------+----------+-------------------------------------+-------------+------------+------------+--------------
 EQ-2026-00911              | 2026-04-01 | 7.60 |    10.00 | 129 km Tenggara BITUNG-SULUT, Indon |          11 |     0.6498 |          4 |        315.8
 EQ-2026-01175              | 2026-06-16 | 6.75 |    10.00 | Sulawesi, Indonesia                 |          12 |     0.6496 |          4 |        296.5
 BMKG-20260914105804-baee22 | 2026-09-14 | 6.20 |   145.00 | 42 km TimurLaut PULAUDOI-MALUT      |          21 |     0.6490 |         27 |        335.0
 EQ-2026-01471              | 2026-08-05 | 6.03 |    10.00 | Halmahera, Indonesia                |          10 |     0.6496 |          4 |        309.8
 EQ-2026-00955              | 2026-05-22 | 5.93 |    10.00 | Northern Molucca Sea                |          13 |     0.6495 |          4 |        318.1
 EQ-2026-01597              | 2026-08-15 | 5.86 |    10.00 | Minahassa Peninsula, Sulawesi       |           7 |     0.6490 |          4 |        213.4
 EQ-2026-00411              | 2026-02-05 | 5.85 |    10.00 | Java, Indonesia                     |          10 |     0.6490 |          4 |        335.1
 BMKG-20260821174143-512a3a | 2026-08-22 | 5.80 |    10.00 | 170 km BaratDaya SUMUR-BANTEN       |          12 |     0.6498 |          5 |        317.7
 EQ-2026-01373              | 2026-07-23 | 5.73 |    10.00 | Northern Molucca Sea                |          12 |     0.6499 |          4 |        316.0
 EQ-2026-00792              | 2026-04-04 | 5.71 |    10.00 | Northern Molucca Sea                |           2 |     0.6485 |          4 |         30.6
(10 rows)


### 4.3 Top 5 Event dengan Kerapatan Anomali Prekursor Tertinggi [FAKTA TERVERIFIKASI]
       bmkg_event_id        |  tanggal   |  mw  | total_anomali | avg_p_peak | rentang_quorum | lead_time_jam 
----------------------------+------------+------+---------------+------------+----------------+---------------
 BMKG-20260914105804-baee22 | 2026-09-14 | 6.20 |            21 |     0.6489 | 4 - 27         | 322.2 - 335.0
 BMKG-20260914014208-6c77b0 | 2026-09-14 | 5.20 |            19 |     0.6490 | 4 - 36         | 313.0 - 313.8
 BMKG-20260901082221-31e3e5 | 2026-09-01 | 5.50 |            13 |     0.6480 | 4 - 4          | 44.4 - 332.4
 EQ-2026-00675              | 2026-04-17 | 5.12 |            13 |     0.6477 | 4 - 4          | 28.4 - 316.4
 EQ-2026-00955              | 2026-05-22 | 5.93 |            13 |     0.6480 | 4 - 4          | 6.1 - 318.1
(5 rows)


---

---

## Status Rekonsiliasi & Mutasi Terkini (Tersinkronisasi Pasca-Opsi B1)

### 1. Pembaruan Status Basis Data [FAKTA TERVERIFIKASI]
- **Riwayat Eksekusi:** Setelah temuan awal kesenjangan ID (`EVT-XXXXXXXX` vs `EQ-20*`/`BMKG-20*`) dan hasil Opsi A awal (`INSERT 0 0` pada 29 baris `public.warnings`), **Opsi B1 telah dieksekusi secara idempoten**.
- **`public.events`:** Bertambah **+53 baris** (`2.306 -> 2.359` baris) dengan `event_id = bmkg_event_id`, `state = 'HISTORICAL'`, `peak_probability` & `fused_probability` pada rentang **`0.644` – `0.6499`** (rata-rata **`0.6491`**).
- **`public.warnings`:** Bertambah **+53 baris** (`29 -> 82` baris; `WRN-EQ-%` / `WRN-BMKG-%`) dengan `probability` pada rentang **`0.644` – `0.6499`** (rata-rata **`0.6491`**).
- **Klarifikasi `0.75`:** Nilai `probability = 0.75` berasal dari `WRN_HIST_20260901_0901001` (`event_id = NULL`, `state = 'HISTORICAL'`) serta entri `NEW`/`UPDATED`/`WRN-RETRO-%`, bukan dari 53 baris backfill.
- **Integritas:** `warnings_event_id_fkey` intact (`0` orphan non-null), baris ke-48 `/opt/pimes/laws/runtime/notification_dispatcher.py` tetap `"parse_mode": "HTML"`, `py_compile` OK, dan `quorum >= 4` tetap terjaga.

### 2. Item Tertunda [BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]
- Penentuan nasib orphan historis `WRN_HIST_20260901_0901001` (`event_id = NULL`, `probability = 0.75`).
- Eksekusi manual operator `SELECT pg_reload_conf();` dan `sudo systemctl restart pimes-web.service` apabila diperlukan.
