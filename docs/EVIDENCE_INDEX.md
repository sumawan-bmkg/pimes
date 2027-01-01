# Indeks Eviden Terpusat — PIMES V9.5-R (`v9.5-r-sidang-20270101`)

**Repositori:** `https://github.com/sumawan-bmkg/pimes.git`  
**Base Commit `main`:** `a13ddace50f57734e30e397057451e016dbb10a5`  
**Tag Rilis Sidang:** `v9.5-r-sidang-20270101`

---

## 1. Dokumen Utama & Visualisasi Repositori (`[FAKTA TERVERIFIKASI]`)

| Berkas | SHA-256 | Peran |
|---|---|---|
| `README.md` | `07d2ee8d4c60e2be83ed017c096e6733ff76f7c724972820ffb263e493385a59` | Ringkasan sidang & *audit-ready*, pemisahan tegas sintetis vs. operasional |
| `docs/graphical_abstract_pimes_v95r_300dpi.png` | `994380a9830f0d5e55b54ff3b06dcee6df121d3663c5d7087ad19be1c1f03a1d` | Graphical Abstract 4-tahap horizontal (300 DPI) |
| `.github/CODEOWNERS` | *(terlacak di `main`)* | Pemilik ulasan & tata kelola repositori (`@sumawan-bmkg`) |
| `RESTORE_RUNBOOK.md` | *(terlacak di `main`)* | Panduan *restore* PostgreSQL `16.16` & cek guardrail |
| `BACKUP_AND_DRYRUN_STATUS.md` | *(terlacak di `main`)* | Bukti *dry-run restore* `15` detik (`38` tabel dasar, `16` view, exit code `0`) |
| `config/runtime.yaml.example` | *(terlacak di `main`)* | Template konfigurasi tanpa secret (`m0_quorum_threshold: 4`, `telegram_parse_mode: "HTML"`) |
| `config/releases/v1.0.yaml` | `50341506bb27505e9227b1f32cdecd92778f6a19a1e9786d9a33ca1e131db154` | Profil rilis `v1.0` (`peak_threshold: 0.75`, tag `v1.0-peak-0.75`; kuorum tetap `4`) |
| `config/releases/v2.0.yaml` | `0d00e4cd2eac153ad0c216b95161fd531c6404e391775b57a19b967f8ef679e4` | Profil rilis `v2.0` (`peak_threshold: 0.60`, tag `v2.0-peak-0.60`; kuorum tetap `4`) |
| `scripts/restore_secrets_template_check.py` | *(terlacak di `main`)* | Validator kelengkapan `62` berkas rahasia karantina tanpa mencetak secret |
| `large_assets_meta/` | `SHA256SUMS_LARGE_ASSETS.txt` (`61` hash) | Inventaris `90` berkas bobot model, `venv_inventory.txt` (`5.0G`), `data_170g_transfer_plan.txt` (`170G`) |

## 2. Paket Manifes Eviden Disertasi & Sandbox (`[FAKTA TERVERIFIKASI]`)

| Paket | Manifes | SHA-256 |
|---|---|---|
| Paket Uji Penguji A–D | `laporan/paket_uji_penguji_ad_v95r/MANIFES_UJI_PENGUJI_AD.md` | `3bcacbe67dbe0231380ff0a9870eda7dfca0565cfa006aa47843b16310c75e3e` |
| Sandbox Riset Sintetis | `research_synthetic_sandbox/MANIFES_SANDBOX_SINTETIS.md` | `5671caac91e2896795ee65b0610edb5956209ab4355c84c7d51caff09fe4d659` |
| Paket Eviden Bab IV (LOCO/WGTM) | `laporan/paket_eviden_bab4_v95r/MANIFES_PAKET_BAB4_V95R.md` | `01281326b88739ebe1d1d7cd7996a7db62f5faea0bacfcdfde536de212106eec` |
| Laporan Revisi Bab IV | `laporan/narasi_disertasi/04_revisi_bab4_pimes_v95r_dan_rencana_migrasi.md` | `061c7f07ba361a2df7fd8c9863e880d28add19351d2951d27dfd49dffba36c51` |
| Addendum Rekonsiliasi P0–P2 | `laporan/narasi_disertasi/05_rekonsiliasi_loco_dan_pre_migration_p0_p2.md` | `50a0ce200dfb9c1d01aa07b264b88c8aca8c4234e12a5acaf0674811da9e6aaf` |
| Diagram Blok Sistem (300 DPI) | `laporan/diagram_sistem_pimes_v95r/diagram_blok_sistem_pimes_v95r_300dpi.png` | `3210922a9099c929eee51537b6220b81bf2bf39fa3c03040af07f07b360e09f1` |
| Snipet DOCX Magnitudo vs. Anomali | `laporan/paket_korelasi_magnitudo_anomali_v95r/snipet_eviden_korelasi_magnitudo_anomali_pimes_v95r.docx` | `38ee43ef41cc4213085eab80ab3c1612dc7f078a5693cae8ea8f116b37156a66` |
| Snipet DOCX Azimuth vs. Anomali | `laporan/paket_korelasi_azimuth_anomali_v95r/snipet_eviden_korelasi_azimuth_anomali_pimes_v95r.docx` | `83af0d755d49d7fcb0724b6d567df03ad34ae3f902c976881cd3c66e1b2330e9` |

## 3. Branch Backup Terenkripsi & Brankas Offline (`[FAKTA TERVERIFIKASI]`)

- **Branch:** `backup/encrypted-v95r-20270101T081945Z` (`6abb68b2043c0da30830363b10e6ad8a86464174`).
- **Enkripsi:** AES-256-CBC PBKDF2 (`200.000` iterasi), 2 bagian ≤30 MiB, SHA-256 gabungan `a3f906ef39e48914f5dbdb0b5c35bb9fdf13e10654c7666c8431fb6274c40f9c`.
- **Di luar Git:** *Keyfile* dekripsi (`D:\backup_pimes_v95r_keys\pimes_v95r_20270101T081945Z.keyfile`) dan `62` berkas rahasia yang tercantum di `system_files/EXCLUDED_BY_SECRET_SCAN.txt`.

## 4. Guardrail Inti & Status Anomali

- **`[FAKTA TERVERIFIKASI]`** `M0_QUORUM_THRESHOLD = 4` (`case_analysis_engine.py:18`, `spatiotemporal_coherence.py:25`), `notification_dispatcher.py:48` tetap `parse_mode: "HTML"`, `warnings = 81`, `WRN_HIST_20260901_0901001 = 0`.
- **`[TEMUAN/ANOMALI]`** `warning_ground_truth_matches` tumbuh `34.767 → 34.822 → 36.032` akibat kebocoran `NULL != NULL`; `geomag_rows = 0` dengan fallback statis `(2.7, -12.0)` di `laws_stlaf_production_runner.py:89–91`; `waveform_1hz = 0`; `CRNN_ACTIVE = 0`; `6` baris `events.peak_probability = 0.0` (`3` di `b1b078`, `3` di `d3750a`).

## 5. Tindakan Manual Terbuka (`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`)

- [ ] Transfer fisik off-host aset besar (`/opt/pimes/data` `170G`, `/opt/pimes/venv` `5.0G`, `opt_pimes_remote_code.tar.zst` `460M`, `90` bobot model).
- [ ] Backup `pg_dump` + SHA-256 WGTM, deduplikasi `PENDING`/`UNMATCHED`, dan penerapan `UNIQUE NULLS NOT DISTINCT` / indeks parsial `WHERE bmkg_event_id IS NULL` (PostgreSQL `16.16`).
- [ ] Aktivasi *ingest* `public.geomagnetic_space_weather_daily` (`0` baris) & arsip *waveform* 1 Hz sebelum mencabut fallback statis `(2.7, -12.0)`.
- [ ] Pengisian ulang aman `62` berkas rahasia saat *cutover* dan evaluasi TSTR pada *holdout* riil.

---

## 6. Verifikasi Data Terbaru & Efektivitas Remediasi WGTM (`2027-01-01T09:31:34Z`)

**Host / Engine:** `bmkg@precursor` (`10.20.229.43`), `PostgreSQL 16.16`, DB `pocc`  
**Sinkronisasi Terkendali:** `pimes_ground_truth_engine.py` → **`GT_SYNC_EXIT_CODE = 0`** (`Retrieved=31, Inserted=0, Deduplicated=31`, evaluasi `81` peringatan selesai), `SCRATCH_REMAINING = 0`.

### 6.1 Rekap `COUNT(*)` & `MAX(ts)` Pasca-Update (`[FAKTA TERVERIFIKASI]`)

| Tabel | `COUNT(*)` | `MAX(ts)` | Status |
|---|---:|---|---|
| `public.bmkg_earthquakes` | `2.213` | `2026-12-31 18:37:02+07` | PASS |
| `public.events` | `4.253` | `2026-12-08 22:24:22+07` | PASS |
| `public.warnings` | `81` | `2026-11-30 15:00:12.034202+07` | PASS (`WRN_HIST_20260901_0901001 = 0`) |
| `public.case_analysis` | `94` | `2026-12-01` | PASS |
| `public.warning_ground_truth_matches` | **`201`** | `2027-01-01 16:31:36.996399+07` | PASS (`MATCHED = 129 / 14` unik, `PENDING = 61`, `UNMATCHED = 11`, `remaining_null_dupes = 0`, `incoming_fk = 0`, `dependent_views = 0`) |
| `public.predictions` | `226.887` | `2027-01-01 16:30:28.37534+07` | PASS |
| `public.geomagnetic_space_weather_daily` | `0` | — | BLOCKED (`[TEMUAN/ANOMALI]`) |

### 6.2 Rekonsiliasi Angka Historis vs. Snapshot `2027-01-01T09:31:34Z`
- **`[FAKTA TERVERIFIKASI]`** `public.warning_ground_truth_matches` sebelumnya membengkak dari `34.767` → `34.822` → `36.032` → `36.043` akibat kebocoran `NULL != NULL` pada `UNIQUE (warning_id, bmkg_event_id)`. Pasca-remediasi backup-first (`2027-01-01T09:26:40Z`), `35.842` baris duplikat `NULL` dihapus dan diganti constraint **`UNIQUE NULLS NOT DISTINCT (warning_id, bmkg_event_id)`** (`unique_warning_bmkg_event`), sehingga total kini stabil di **`201` baris** dengan `remaining_null_dupes = 0` meski `pimes_ground_truth_engine.py` dijalankan ulang.
- **`[FAKTA TERVERIFIKASI]`** `public.bmkg_earthquakes` tumbuh normal dari `2.209` (snapshot Bab IV) → `2.213` (snapshot `2027-01-01`).

### 6.3 Status `systemd`, Ruang Disk & Guardrail (`[FAKTA TERVERIFIKASI]`)
- **Layanan & Disk:** `6` layanan aktif (`pimes-api`, `pimes-dashboard`, `pimes-phase4-shadow`, `pimes-runtime`, `pimes-telegram-worker`, `pimes-web`), `FAILED_SERVICES = 0`, `13` timer aktif, `/dev/sda2` `244G/492G` (`53%`, sisa **`223G`**).
- **Guardrail Inti:** `M0_QUORUM_THRESHOLD = 4` (`case_analysis_engine.py:18`, `spatiotemporal_coherence.py:25`), `notification_dispatcher.py:48` tetap `parse_mode: "HTML"`, `WRN_HIST_20260901_0901001 = 0`, `CRNN_ACTIVE_COUNT = 0`.
- **Referensi Profil & Tag Tetap Utuh:** `v9.5-r-sidang-20270101`, `v1.0-peak-0.75` (`peak_threshold: 0.75`), `v2.0-peak-0.60` (`peak_threshold: 0.60`), serta cabang backup `backup/encrypted-v95r-20270101T081945Z` dan `backup/encrypted-v1-v2-20270101`.

### 6.4 Anomali `BLOCKED` & Item Terbuka (`[TEMUAN/ANOMALI]` / `[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`)
- `[TEMUAN/ANOMALI]` `geomag_rows = 0` (fallback statis `(2.7, -12.0)` tetap di `laws_stlaf_production_runner.py:89–91`).
- `[TEMUAN/ANOMALI]` `waveform_1hz = 0` tabel di skema `public`.
- `[TEMUAN/ANOMALI]` `6` baris `events.peak_probability = 0.0` (`3` pada `b1b078`, `3` pada `d3750a`).
- `[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]` Aktivasi *ingest* cuaca antariksa & *waveform* 1 Hz, perbaikan *writer* `events.peak_probability`, kalibrasi orientasi H/D/Z, serta evaluasi TSTR pada *holdout* riil.