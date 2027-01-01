# Addendum Audit *Read-Only* P0–P2 — Rekonsiliasi Snapshot, Pre-Migration Check & Sensitivitas LOCO (PIMES V9.5-R)

**Waktu Audit (UTC):** `2026-12-29T23:36:38Z`  
**Host / Basis Data:** `bmkg@precursor` (`10.20.229.43`), `PostgreSQL 16.16`, DB `pocc` (nol mutasi DB, nol perubahan kode produksi, nol perubahan guardrail)

---

## 0. Verifikasi Guardrail (`[FAKTA TERVERIFIKASI]`)

- `/opt/pimes/laws/runtime/notification_dispatcher.py` baris ke-48: `payload = {"chat_id": channel_id, "text": tg_text, "parse_mode": "HTML"}`
- `M0_QUORUM_THRESHOLD = 4` di `/opt/pimes/web/case_analysis_engine.py:18` dan `/opt/pimes/web/spatiotemporal_coherence.py:25`
- `WRN_HIST_20260901_0901001 = 0`, `bmkg_earthquakes = 2.209`, `wgtm_total = 34.767`, `wgtm_matched = 129`.

---

## 1. TUGAS P0 — Kotak Rekonsiliasi Snapshot (`[FAKTA TERVERIFIKASI]`)

> **Rekonsiliasi Snapshot Audit Awal vs. Audit Forensik:**  
> Transisi jumlah data **bukan inkonsistensi**, melainkan pertumbuhan operasional normal selama Desember 2026:
> - **`public.bmkg_earthquakes`:** `2.147` baris sebelum `2026-12-01` (selaras dengan snapshot awal `2.148` dengan perbedaan batas zona waktu) + **`62` baris baru** sejak `2026-12-01` s.d. `2026-12-29` = **`2.209` baris** (`event_time_utc`: `2025-12-31` s.d. `2026-12-29`).
> - **`public.warning_ground_truth_matches` (`MATCHED`):**
>   - `2026-09-03`: `1` baris (`1` gempa)
>   - `2026-09-05`: `1` baris (`1` gempa)
>   - `2026-09-09`: `1` baris (`1` gempa)
>   - `2026-11-25`: `11` baris (`8` gempa)
>   - `2026-11-28`: `3` baris (`1` gempa)
>   - **Subtotal s.d. akhir November 2026:** **`17` baris / `12` gempa unik** (identik dengan audit awal).
>   - `2026-12-06`: `+56` baris (`1` gempa: `BMKG-20261206060318-b1b078`, M`5.10`)
>   - `2026-12-10`: `+56` baris (`1` gempa: `BMKG-20261209180121-d3750a`, M`5.30`)
>   - **Total per `2026-12-29T23:36:38Z`:** **`129` baris / `14` gempa unik**.

*Catatan:* Draf revisi siap tempel untuk 4 bagian Bab IV (`(a) Error Azimuth`, `(b) Geomagnetic Penalty Loss`, `(c) CRNN Bridge`, `(d) Akurasi Magnitudo dua lapis`) merujuk langsung pada [04_revisi_bab4_pimes_v95r_dan_rencana_migrasi.md](file:///d:/opt/pimes/laporan/narasi_disertasi/04_revisi_bab4_pimes_v95r_dan_rencana_migrasi.md) (SHA-256: `061c7f07ba361a2df7fd8c9863e880d28add19351d2951d27dfd49dffba36c51`).

---

## 2. TUGAS P1 — *Pre-Migration Read-Only Check*

### 2.1 Referensi FK & View ke `public.warning_ground_truth_matches` (`[FAKTA TERVERIFIKASI]`)
- **Foreign keys masuk (`confrelid`):** **`0`** baris.
- **Dependent views (`pg_depend`):** **`0`** baris.
- Kesimpulan struktural: deduplikasi terkendali `PENDING` (`16.738`) dan `UNMATCHED` (`17.900`) aman terhadap integritas FK maupun view dependen setelah *backup* `pg_dump`.

### 2.2 Audit `events.peak_probability` pada Dua Klaster Dominan (`[TEMUAN/ANOMALI]`)

| `bmkg_event_id` | Baris | Missing `event_id` | `e_peak NULL` | `e_peak = 0` | `e_peak > 0` | `min–max e_peak` | `min–max e_fused` | `min–max w_prob` |
|---|---:|---:|---:|---:|---:|---|---|---|
| `BMKG-20261206060318-b1b078` | `56` | `0` | `0` | **`3`** | `53` | `0–0.6499` | `0.644–0.6499` | `0.6440–0.7725` |
| `BMKG-20261209180121-d3750a` | `56` | `0` | `0` | **`3`** | `53` | `0–0.6499` | `0.644–0.6499` | `0.6440–0.7725` |

Kedua klaster tidak memiliki `event_id` hilang maupun `NULL`, tetapi tepat **`3` baris** per klaster mencatat `events.peak_probability = 0` sementara `events.fused_probability` dan `warning_probability` bernilai positif (`0.6440–0.7725`).

### 2.3 Audit `public.geomagnetic_space_weather_daily` (`[TEMUAN/ANOMALI]`)
- Skema tabel sudah lengkap (`17` kolom: `id`, `observation_date_utc`, `timestamp_utc`, `kp`, `dst`, `kp_min`, `kp_max`, `kp_mean`, `dst_min`, `dst_max`, `dst_mean`, `source`, `source_timestamp`, `ingested_at`, `data_quality`, `provenance_hash`, `created_at`).
- **Jumlah baris aktual: `total_rows = 0` (KOSONG)**.
- Implikasi: perbaikan `get_latest_cosmic_indices(conn)` pada `laws_stlaf_production_runner.py:89–91` tidak dapat menggantikan nilai statis `(2.7, -12.0)` hanya dengan kueri `SELECT`; pipeline ingesti data geomagnetik harian harus diaktifkan dan diverifikasi terlebih dahulu.

---

## 3. TUGAS P2 — Sensitivitas *Leave-One-Cluster-Out* (LOCO, `[FAKTA TERVERIFIKASI]`)

| Subset | `n` | `mag` vs `lead_h` ($\rho$, $p$) | `mag` vs `dist_km` ($\rho$, $p$) | `mag` vs `warn_prob` ($\rho$, $p$) | `mag` vs `e_peak_prob` ($\rho$, $p$) |
|---|---:|---|---|---|---|
| `all_129_raw` | `129` | `+0.628583` (`0.000000`) | `-0.535621` (`0.000000`) | `-0.102183` (`0.249196`) | `-0.121906` (`0.168745`) |
| `all_14_unique_earliest` | `14` | `+0.092614` (`0.752840`) | `+0.297686` (`0.301291`) | `-0.044594` (`0.879681`) | `-0.534369` (`0.049007`) |
| `loco_drop_b1b078_73_rows` | `73` | `+0.164686` (`0.163827`) | `-0.015019` (`0.899638`) | `-0.210810` (`0.073414`) | `-0.248747` (`0.033830`) |
| `loco_drop_b1b078_13_unique` | `13` | `+0.184829` (`0.545505`) | `+0.286899` (`0.341915`) | `-0.176232` (`0.564664`) | `-0.441055` (`0.131395`) |
| `loco_drop_d3750a_73_rows` | `73` | `-0.184731` (`0.117677`) | **`+0.545705` (`0.000001`)** | `-0.210810` (`0.073414`) | `-0.248747` (`0.033830`) |
| `loco_drop_d3750a_13_unique` | `13` | `+0.038621` (`0.900314`) | `+0.408279` (`0.166051`) | `-0.133149` (`0.664549`) | `-0.441055` (`0.131395`) |
| `loco_drop_both_17_rows` | `17` | `+0.008680` (`0.973624`) | `+0.483901` (`0.049051`) | `-0.363820` (`0.151128`) | `-0.363820` (`0.151128`) |
| `loco_drop_both_12_unique` | `12` | `+0.147629` (`0.647046`) | `+0.400709` (`0.196750`) | `-0.307965` (`0.330138`) | `-0.307965` (`0.330138`) |

**Bukti kuat *cluster leverage*:** menghapus satu klaster `d3750a` saja membalik korelasi `mag` vs `dist_km` dari **`-0.535621`** menjadi **`+0.545705`** (ayunan `1.08` unit korelasi), sedangkan seluruh uji pada lapis unik (`n=14`, `n=13`, `n=12`) tidak signifikan terhadap `lead_h`, `dist_km`, maupun `warn_prob`.

---

## 4. Rencana Sinkronisasi Manifes & Status Migrasi (`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`)

- Artefak narasi siap didaftarkan ke `MANIFES_EVIDEN_DISERTASI.md` & `tabel/manifes_artefak_disertasi.csv`:
  - `03_audit_korelasi_magnitudo_azimuth_dan_duplikasi_wgtm.md` (`11.276` byte, SHA-256: `cd548fd6fe67a58c04e6c79a318c9831e9f75d3d4796efb151d1001b57403052`)
  - `04_revisi_bab4_pimes_v95r_dan_rencana_migrasi.md` (`14.060` byte, SHA-256: `061c7f07ba361a2df7fd8c9863e880d28add19351d2951d27dfd49dffba36c51`)
  - `05_rekonsiliasi_loco_dan_pre_migration_p0_p2.md` (dihash pasca-penulisan)
- Eksekusi **`pg_dump` + SHA-256**, deduplikasi `PENDING`/`UNMATCHED`, pemasangan **`UNIQUE NULLS NOT DISTINCT`** (atau indeks parsial `WHERE bmkg_event_id IS NULL`), serta pengisian `public.geomagnetic_space_weather_daily` tetap berstatus **`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`** hingga disetujui secara eksplisit.
