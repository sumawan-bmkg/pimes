# Bab IV (Tambahan Eviden) — Audit Korelasi Magnitudo, Kelayakan Azimuth, dan Forensik Duplikasi `warning_ground_truth_matches`

**Waktu Eksekusi Audit (UTC):** `2026-12-29T23:27:17Z` (korelasi & skema) dan `2026-12-29T23:29:02Z` (forensik duplikasi WGTM)  
**Host / Basis Data:** `bmkg@precursor` (`10.20.229.43`), PostgreSQL `pocc` (akses *read-only*, nol mutasi DB, nol perubahan kode produksi)  
**Interpreter Statistik:** `/home/bmkg/miniconda3/envs/pimes-prod/bin/python` (`psycopg2`, `scipy`, `numpy`)

---

## 1. Verifikasi Guardrail & Integritas Tabel `pocc`

- **`[FAKTA TERVERIFIKASI]` Guardrail produksi tetap utuh:**
  - `/opt/pimes/laws/runtime/notification_dispatcher.py` baris ke-48:
    `payload = {"chat_id": channel_id, "text": tg_text, "parse_mode": "HTML"}`
  - `M0_QUORUM_THRESHOLD = 4` aktif di `/opt/pimes/web/case_analysis_engine.py:18` dan `/opt/pimes/web/spatiotemporal_coherence.py:25` (`quorum >= 4`).
  - `WRN_HIST_20260901_0901001` pada `public.warnings`: **`0`** baris.
- **`[FAKTA TERVERIFIKASI]` Hitungan baris aktual skema `public`:**

| Tabel | Jumlah Baris |
|---|---:|
| `public.bmkg_earthquakes` | `2.209` |
| `public.warning_ground_truth_matches` | `34.767` |
| `public.warnings` | `81` |
| `public.events` | `4.253` |
| `public.case_analysis` | `94` |

---

## 2. Temuan Forensik Duplikasi pada `public.warning_ground_truth_matches`

### 2.1 Rincian Status & Duplikasi Kunci (`[FAKTA TERVERIFIKASI]`)

| `match_status` | Total Baris | Pasangan Unik `(warning_id, bmkg_event_id)` | Distinct `warning_id` | Distinct `event_id` | Min–Max Duplikat/Kunci | Kunci Terduplikasi | Rentang `created_at` |
|---|---:|---:|---:|---:|---:|---:|---|
| `MATCHED` | `129` | `129` | `70` | `69` | `1–1` | `0` | `2026-09-03` s.d. `2026-12-10` |
| `PENDING` | `16.738` | `62` | `62` | `61` | `10–393` | `62` | `2026-11-25` s.d. `2026-12-06` |
| `UNMATCHED` | `17.900` | `11` | `11` | `11` | `1.270–1.663` | `11` | `2026-11-25` s.d. `2026-12-30` |

Seluruh baris berasal dari `source = 'PIMES_GT_MATCHING_ENGINE'` dan `matching_rule_version = 'PIMES_GT_RULE_V1'`.

### 2.2 Dua Akar Masalah Berbeda (`[TEMUAN/ANOMALI]`)

1. **Duplikasi `PENDING` dan `UNMATCHED` akibat semantik `NULL` pada indeks `UNIQUE`:**
   - Tabel `public.warning_ground_truth_matches` memiliki constraint:
     `UNIQUE (warning_id, bmkg_event_id)` (`unique_warning_bmkg_event`).
   - Pada status `PENDING` dan `UNMATCHED`, kolom `bmkg_event_id` bernilai `NULL`.
   - Dalam PostgreSQL standar, dua nilai `NULL` dianggap **tidak sama** (`NULL != NULL`) pada indeks `UNIQUE` biasa.
   - Akibatnya, setiap kali `pimes-ground-truth.timer` (berjalan tiap ~30 menit; jadwal berikutnya `06:44:32 WIB`) mengeksekusi mesin pencocokan (`pimes_ground_truth_engine.py`), penyisipan baru untuk `(warning_id, NULL)` tidak memicu konflik sehingga baris `UNMATCHED` terus membengkak hingga `1.663` salinan per peringatan.
   - *Rekomendasi perbaikan non-destruktif (belum diterapkan; di luar cakupan audit read-only ini):* gunakan indeks parsial `CREATE UNIQUE INDEX ... ON warning_ground_truth_matches (warning_id, match_status) WHERE bmkg_event_id IS NULL;` atau `UNIQUE NULLS NOT DISTINCT (warning_id, bmkg_event_id)` setelah deduplikasi terkendali berbasis backup.

2. **Pseudoreplikasi `MATCHED` (*many-to-one* peringatan ke gempa):**
   - Tidak ada duplikasi kunci `(warning_id, bmkg_event_id)` pada `MATCHED` (`129` baris = `129` pasangan unik).
   - Namun, **`129` baris tersebut hanya berasal dari `14` gempa BMKG unik (`bmkg_event_id`)**:
     - `BMKG-20261206060318-b1b078` (M`5.10`, jarak `366.30 km`): **`56`** peringatan (`55` `event_id`), `lead_time_s = 511385.97–611318.99` (`2026-12-06`).
     - `BMKG-20261209180121-d3750a` (M`5.30`, jarak `221.37 km`): **`56`** peringatan (`55` `event_id`), `lead_time_s = 813668.97–913601.99` (`2026-12-10`).
     - Kedua gempa tersebut saja menyumbang **`112` dari `129` baris (`86,8%`)**.
     - `12` gempa sisanya hanya menyumbang **`17` baris** (`BMKG-20261125120811-ee7d29`: 3; `BMKG-20261127192805-0ac6f1`: 3; `BMKG-20261106190701-4c4fc8`: 2; serta 9 gempa masing-masing 1 baris).

---

## 3. Hasil Uji Korelasi Magnitudo terhadap Dataset

### 3.1 Statistik Deskriptif (`[FAKTA TERVERIFIKASI]`)

| Subset & Variabel | `n` | Min | Q1 | Median | Q3 | IQR | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| `MATCHED` — `earthquake_magnitude` | `129` | `4.1` | `5.1` | `5.1` | `5.3` | `0.2` | `5.5` |
| `MATCHED` — `warning_probability` | `129` | `0.6214` | `0.6488` | `0.6495` | `0.6498` | `0.001` | `0.7913` |
| `MATCHED` — `lead_time_seconds` | `129` | `25621.0` | `511385.97` | `714916.0` | `813668.97` | `302283.0` | `1123691.0` |
| `MATCHED` — `lead_time_hours` | `129` | `7.1169` | `142.0517` | `198.5878` | `226.0192` | `83.9675` | `312.1364` |
| `MATCHED` — `distance_km` | `129` | `58.5` | `221.37` | `324.44` | `366.3` | `144.93` | `495.35` |
| `PENDING` — `warning_probability` | `16.738` | `0.6336` | `0.649` | `0.6495` | `0.6498` | `0.0008` | `0.7725` |
| `UNMATCHED` — `warning_probability` | `17.900` | `0.6313` | `0.6453` | `0.6705` | `0.7137` | `0.0684` | `0.7806` |
| `bmkg_earthquakes` (semua) — `magnitude` | `2.209` | `1.8` | `4.1` | `4.37` | `4.7` | `0.6` | `8.43` |
| `bmkg_earthquakes` (`MATCHED` unik) — `magnitude` | `14` | `4.1` | `4.3` | `4.65` | `4.9` | `0.6` | `5.5` |
| `bmkg_earthquakes` (tidak `MATCHED`) — `magnitude` | `2.195` | `1.8` | `4.1` | `4.37` | `4.7` | `0.6` | `8.43` |

### 3.2 Korelasi Non-Parametrik Spearman $\rho$ & Kendall $\tau$-b (`[FAKTA TERVERIFIKASI]`)

| Subset Analisis | Pasangan Variabel | `n` | Spearman $\rho$ | $p$ (Spearman) | Kendall $\tau$-b | $p$ (Kendall) | Interpretasi |
|---|---|---:|---:|---:|---:|---:|---|
| `MATCHED` semua baris *(pseudoreplikasi!)* | Mag vs `warning_probability` | `129` | `-0.102183` | `0.249196` | `-0.080694` | `0.251561` | Tidak signifikan |
| `MATCHED` semua baris *(pseudoreplikasi!)* | Mag vs `e_peak_probability` | `129` | `-0.121906` | `0.168745` | `-0.096399` | `0.170677` | Tidak signifikan |
| `MATCHED` semua baris *(pseudoreplikasi!)* | Mag vs `lead_time_seconds` | `129` | `+0.628583` | `<0.000001` | `+0.589756` | `<0.000001` | **Artifak duplikasi 2 gempa (`112/129`)** |
| `MATCHED` semua baris *(pseudoreplikasi!)* | Mag vs `distance_km` | `129` | `-0.535621` | `<0.000001` | `-0.511318` | `<0.000001` | **Artifak duplikasi 2 gempa (`112/129`)** |
| Dedup: peringatan paling awal per gempa | Mag vs `warning_probability` | `14` | `-0.044594` | `0.879681` | `0.000000` | `1.000000` | Tidak signifikan |
| Dedup: peringatan paling awal per gempa | Mag vs `lead_time_seconds` | `14` | `+0.092614` | `0.752840` | `+0.067049` | `0.741433` | Tidak signifikan |
| Dedup: peringatan paling awal per gempa | Mag vs `distance_km` | `14` | `+0.297686` | `0.301291` | `+0.223495` | `0.271396` | Tidak signifikan (arah berbalik) |
| Dedup: median per gempa | Mag vs `warning_probability` | `14` | `-0.274945` | `0.341428` | `-0.182860` | `0.375629` | Tidak signifikan |
| Dedup: median per gempa | Mag vs `lead_time_seconds` | `14` | `-0.178612` | `0.541239` | `-0.089398` | `0.659980` | Tidak signifikan (arah berbalik) |
| Dedup: median per gempa | Mag vs `distance_km` | `14` | `+0.260200` | `0.368959` | `+0.178796` | `0.378923` | Tidak signifikan (arah berbalik) |

### 3.3 Uji Beda Distribusi Mann-Whitney U (`two-sided`, `[FAKTA TERVERIFIKASI]`)

| Perbandingan | `n1` | `n2` | `U` | `p-value` | Catatan |
|---|---:|---:|---:|---:|---|
| `warning_probability`: `MATCHED` vs `UNMATCHED` | `129` | `17.900` | `876765.0` | `0.000002` | Terbias pseudoreplikasi (`11` kunci unik `UNMATCHED`) |
| `warning_probability`: `MATCHED` vs `PENDING` | `129` | `16.738` | `1056642.0` | `0.675900` | Tidak signifikan (juga terduplikasi) |
| `bmkg_earthquakes.magnitude`: `MATCHED` unik vs non-`MATCHED` | `14` | `2.195` | `20012.5` | `0.050765` | *Borderline*; median `4.65` vs `4.37`; *range censoring* M`4.1–5.5` |

---

## 4. Audit Kelayakan Uji Korelasi Azimuth (`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`)

| Tabel.Kolom | Total Baris | Non-Null | Non-Zero | Distinct | Min | Max | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `predictions.azimuth` | `222.597` | `222.597` | `3.472` (`1,56%`) | `3.069` | `0` | `124.75015` | `98,44%` bernilai `0` |
| `anomaly_registry.dca_direction_deg` | `12.506` | `1` | `1` | `1` | `142.5` | `142.5` | Hanya `1` baris terisi |
| `anomaly_registry.dca_amplitude` | `12.506` | `1` | `1` | `1` | `0.88` | `0.88` | Hanya `1` baris terisi |
| `anomaly_registry.dca_consensus_r` | `12.506` | `1` | `1` | `1` | `0.78` | `0.78` | Hanya `1` baris terisi |
| `anomaly_registry.dca_spread_deg` | `12.506` | `1` | `1` | `1` | `24.5` | `24.5` | Hanya `1` baris terisi |
| `anomaly_registry.dca_epicenter_angular_error_deg` | `12.506` | `1` | `1` | `1` | `68.42` | `68.42` | Hanya `1` baris terisi |
| `oaf_evidence.dca_direction` | `1.501` | `1.501` | — | `1` | `"NE"` | `"NE"` | Konstan / placeholder |
| `oaf_evidence.dca_consensus` | `1.501` | `1.501` | `1.501` | `1` | `0.72` | `0.72` | Konstan / placeholder |

**Kesimpulan:** Korelasi sirkular Jammalamadaka-Sarma belum dapat dihitung secara sah dari database `pocc` karena ketiadaan pasangan azimuth–bearing terkalibrasi yang memadai. Diperlukan kalibrasi orientasi sensor H/D/Z, perhitungan *initial bearing* stasiun-ke-episenter BMKG, penanganan ambiguitas polarisasi $180^\circ$ ($\Delta\theta_{180}$), dan keterisian `n >= 15–20` pasang unik.

---

## 5. Daftar `14` Gempa BMKG Unik (`MATCHED`, `[FAKTA TERVERIFIKASI]`)

| `bmkg_event_id` | Mag | Baris `MATCHED` | Distinct `warning_id` | Distinct `event_id` | Min–Max `lead_time_s` | Min–Max `distance_km` | Tanggal Buat |
|---|---:|---:|---:|---:|---:|---:|---|
| `BMKG-20261206060318-b1b078` | `5.10` | `56` | `56` | `55` | `511385.97–611318.99` | `366.30` | `2026-12-06` |
| `BMKG-20261209180121-d3750a` | `5.30` | `56` | `56` | `55` | `813668.97–913601.99` | `221.37` | `2026-12-10` |
| `BMKG-20261125120811-ee7d29` | `5.50` | `3` | `3` | `3` | `691691.00–1123691.00` | `392.19–495.35` | `2026-11-25` |
| `BMKG-20261127192805-0ac6f1` | `4.30` | `3` | `3` | `3` | `545285.00–1063685.00` | `169.47–268.92` | `2026-11-28` |
| `BMKG-20261106190701-4c4fc8` | `4.90` | `2` | `2` | `2` | `25621.00–1062421.00` | `271.33–477.78` | `2026-11-25` |
| `BMKG-20260901105310-5b2331` | `4.30` | `1` | `1` | `1` | `61503.00` | `442.22` | `2026-09-03` |
| `BMKG-20260905105915-98a3c8` | `4.90` | `1` | `1` | `1` | `407468.00` | `197.96` | `2026-09-05` |
| `BMKG-20260909002323-9eb03b` | `4.40` | `1` | `1` | `1` | `714916.00` | `167.33` | `2026-09-09` |
| `BMKG-20261019101056-3bcc6c` | `4.70` | `1` | `1` | `1` | `79856.00` | `467.60` | `2026-11-25` |
| `BMKG-20261103114349-d2e65d` | `4.20` | `1` | `1` | `1` | `690229.00` | `345.31` | `2026-11-25` |
| `BMKG-20261103153750-2c74b9` | `4.80` | `1` | `1` | `1` | `963470.00` | `297.87` | `2026-11-25` |
| `BMKG-20261103202835-969f70` | `4.10` | `1` | `1` | `1` | `894515.00` | `58.50` | `2026-11-25` |
| `BMKG-20261112191440-7f3b7f` | `4.60` | `1` | `1` | `1` | `976480.00` | `428.53` | `2026-11-25` |
| `BMKG-20261121195218-b83073` | `4.20` | `1` | `1` | `1` | `1065138.00` | `324.44` | `2026-11-25` |
