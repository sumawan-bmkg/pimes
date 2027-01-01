# PIMES V9.5-R — Arsip Sistem, Eviden Disertasi Bab IV & Sandbox Riset Sintetis

**Precursor Intelligence & Multi-station Evaluation System (PIMES V9.5-R)** — Repositori arsip bersih (bebas kredensial/dump DB) yang memuat kode produksi tersanitasi, `35` unit `systemd`, paket eviden Bab IV, pengujian permintaan penguji (Tugas A–D), diagram arsitektur 300 DPI/SVG/PDF, snipet DOCX siap cetak, serta sandbox riset sintetis terisolasi.

![Graphical Abstract PIMES V9.5-R](docs/graphical_abstract_pimes_v95r_300dpi.png)

---

## 1. Ringkasan Sistem & Guardrail Aktif (`[FAKTA TERVERIFIKASI]`)

- **Gerbang Kuorum Multi-Stasiun:** `M0_QUORUM_THRESHOLD = 4` (`quorum >= 4` stasiun aktif) pada `case_analysis_engine.py:18` dan `spatiotemporal_coherence.py:25`.
- **Kanal Notifikasi Telegram:** `/opt/pimes/laws/runtime/notification_dispatcher.py:48` mempertahankan `payload = {"chat_id": channel_id, "text": tg_text, "parse_mode": "HTML"}` (bukan `MarkdownV2`).
- **Integritas Peringatan:** `public.warnings = 81` baris dengan `WRN_HIST_20260901_0901001 = 0`.
- **Pemisahan CRNN Bridge:** `CRNN_ACTIVE_COUNT = 0` dan `CRNN_ALL_COUNT = 0` pada `/opt/pimes`; CRNN Bridge diposisikan terpisah/konseptual dan **tidak** memiliki otoritas menurunkan `quorum >= 4`.
- **Keamanan Repositori:** `0` berkas rahasia/dump DB terlacak pada branch `main` (riwayat warisan `DeployPrecursor` tidak diunggah karena pola `PGPASSWORD` pada skrip lama `laws/phase4_deployment/verify_db_records.sh:11`).

---

## 2. Pemisahan Tegas: *Synthetic Unit Self-Test* vs. Performa Operasional `pocc`

| Dimensi | Nilai / Status | Label |
|---|---|---|
| **Operasional `pocc` (Snapshot Bab IV, `2026-12-30`)** | `bmkg_earthquakes = 2.209` (`2.147` pra-Des + `62` Des), `warnings = 81`, `events = 4.253`, `case_analysis = 94` | `[FAKTA TERVERIFIKASI]` |
| **Operasional `pocc` (Snapshot Backup, `2027-01-01`)** | `bmkg_earthquakes = 2.213`, `warnings = 81`, `events = 4.253`, `case_analysis = 94`, `predictions = 226.791` (`azimuth != 0`: `3.472` = `1,53%`) | `[FAKTA TERVERIFIKASI]` |
| **Korelasi Magnitudo Dedup (`n = 14` gempa unik)** | `lead_h` (`ρ = +0,093, p = 0,753`), `dist_km` (`ρ = +0,298, p = 0,301`), `warn_prob` (`ρ = −0,045, p = 0,880`), `e_fused_prob` (`n = 12, ρ = −0,446, p = 0,146`) — seluruhnya **tidak signifikan** | `[FAKTA TERVERIFIKASI]` |
| **Uji Unit Sintetis (`research_synthetic_sandbox/`)** | *Cone of Influence* (COI) `128s`: `0,1641` (strict unpadded) vs `512s`: `0,6941` (`1,0000` reflect-eff.); kalibrasi *temperature scaling* (`T = 0,0829`) menurunkan `ECE` sintetis `0,2078 → 0,0000` (`Brier 0,0443 → 0,0000`) | `[FAKTA TERVERIFIKASI]` *(murni uji unit sintetis — **BUKAN** performa operasional `pocc`; rentan overfitting pada data riil)* |

---

## 3. Anomali & Keterbatasan Data Aktual

- **`[TEMUAN/ANOMALI]` Kebocoran `NULL != NULL` pada `public.warning_ground_truth_matches`:** Total baris tumbuh dari `34.767` → `34.778` → `34.811` → `34.822` → **`36.032`** (`PENDING = 16.738`, `UNMATCHED` terus bertambah; `0` FK masuk & `0` dependent view) akibat constraint `UNIQUE (warning_id, bmkg_event_id)` saat `bmkg_event_id IS NULL`.
- **`[TEMUAN/ANOMALI]` Pseudoreplikasi *Many-to-One* & *Cluster Leverage*:** `MATCHED = 129` baris hanya berasal dari **`14` gempa unik**. Dua klaster Desember (`BMKG-20261206060318-b1b078`, M`5.10`, `n = 56`; `BMKG-20261209180121-d3750a`, M`5.30`, `n = 56`) menyumbang `112/129` (`86,8%`). Menghapus `d3750a` saja (LOCO, `n = 73`) membalik `mag` vs `dist_km` dari `ρ = −0,535621` ke `ρ = +0,545705`.
- **`[TEMUAN/ANOMALI]` Artefak `events.peak_probability = 0.0`:** Terdapat `6` baris (`3` di `b1b078`, `3` di `d3750a`) dengan `events.peak_probability = 0.0` meski `fused_probability` & `warning_probability` positif (`0.6440–0.7725`), memicu uji beda semu (`MWU p = 0.028389*`).
- **`[TEMUAN/ANOMALI]` Cuaca Antariksa Kosong & Fallback Statis:** `public.geomagnetic_space_weather_daily = 0` baris; `get_latest_cosmic_indices()` di `laws_stlaf_production_runner.py:89–91` mengembalikan nilai statis `(2.7, -12.0)`. Jangan dihapus sebelum *ingest* aktif terverifikasi.
- **Azimuth & *Waveform* 1 Hz (Tertunda):** `waveform_1hz_tables = 0`, `predictions.azimuth != 0` hanya `1,53%–1,56%`, `anomaly_registry.dca_direction_deg` hanya `1` non-null, `oaf_evidence.dca_direction` konstan `"NE"`. Korelasi sirkular azimuth dikunci sebagai analisis sensitivitas hingga data terkalibrasi tersedia.

---

## 4. Peta Arsip, Backup & Pemulihan Portabel

| Komponen | Lokasi / Commit | Keterangan |
|---|---|---|
| **Branch `main`** | Commit sebelum pembaruan ini: `7d4a0b3133fa23e23aefa569bb17493e646b11ff` | Kode `/opt/pimes` tersanitasi (`system_files/`), `35` unit `systemd`, eviden Bab IV, diagram 300 DPI/SVG/PDF, snipet DOCX, `research_synthetic_sandbox/` |
| **Branch Backup Terenkripsi** | `backup/encrypted-v95r-20270101T081945Z` (`6abb68b2043c0da30830363b10e6ad8a86464174`) | Dump DB `pocc` + workspace lokal terenkripsi AES-256-CBC PBKDF2 (`200.000` iterasi, 2 bagian ≤30 MiB, SHA-256 gabungan `a3f906ef...`). *Keyfile* disimpan offline di luar Git |
| **Dry-Run Restore PG `16.16`** | `BACKUP_AND_DRYRUN_STATUS.md` | `pg_restore --no-owner --no-acl --exit-on-error`: exit code `0`, `15` detik, `38` tabel dasar & `16` view (`100%` paritas) |
| **Inventaris Aset Besar** | `large_assets_meta/` | `SHA256SUMS_LARGE_ASSETS.txt` (`61` SHA-256), `model_weights_inventory.txt` (`90` berkas), `venv_inventory.txt` (`5.0G`), `data_170g_transfer_plan.txt` (`170G`) |
| **Profil Rilis `v1.0` & `v2.0`** | `config/releases/v1.0.yaml`, `config/releases/v2.0.yaml` | `v1.0` (`peak_threshold = 0.75`, tag `v1.0-peak-0.75`) & `v2.0` (`peak_threshold = 0.60`, tag `v2.0-peak-0.60`); guardrail kuorum tetap `4` & cabang `backup/encrypted-v95r-20270101T081945Z` tidak diubah |
| **Indeks Eviden Terpusat** | `docs/EVIDENCE_INDEX.md` | Pemetaan lengkap SHA-256, paket disertasi, branch terenkripsi, & tag `v9.5-r-sidang-20270101` |
| **Template & Validator Cutover** | `scripts/restore_secrets_template_check.py`, `config/runtime.yaml.example`, `.env.example`, `RESTORE_RUNBOOK.md` | Validasi kelengkapan `62` berkas sensitif di `system_files/EXCLUDED_BY_SECRET_SCAN.txt` tanpa mencetak secret |

### Paket Manifes Terverifikasi (`[FAKTA TERVERIFIKASI]`)
- `laporan/paket_uji_penguji_ad_v95r/MANIFES_UJI_PENGUJI_AD.md` — `3bcacbe67dbe0231380ff0a9870eda7dfca0565cfa006aa47843b16310c75e3e` (`MISMATCHES = 0`)
- `research_synthetic_sandbox/MANIFES_SANDBOX_SINTETIS.md` — `5671caac91e2896795ee65b0610edb5956209ab4355c84c7d51caff09fe4d659` (`MISMATCHES = 0`)
- `laporan/paket_eviden_bab4_v95r/MANIFES_PAKET_BAB4_V95R.md` — `01281326b88739ebe1d1d7cd7996a7db62f5faea0bacfcdfde536de212106eec`

---

## 5. Checklist Tindak Lanjut di Luar GitHub (Status: Tertunda)

- [ ] Simpan *keyfile* dekripsi (`D:\backup_pimes_v95r_keys\pimes_v95r_20270101T081945Z.keyfile`) di penyimpanan *offline*/brankas terpisah dari GitHub.
- [ ] Isi ulang secara aman `62` berkas sensitif dari *vault* (termasuk `laws/runtime/config/runtime.yaml`) saat *cutover*, lalu validasi dengan `python3 scripts/restore_secrets_template_check.py`.
- [ ] Transfer off-host aset biner besar (`opt_pimes_remote_code.tar.zst` `460M`, `90` bobot model, `/opt/pimes/venv` `5.0G`, `/opt/pimes/data` `170G`) saat koneksi LAN/off-peak sesuai `large_assets_meta/data_170g_transfer_plan.txt`.
- [ ] Backup `pg_dump` + SHA-256 `public.warning_ground_truth_matches`, deduplikasi `PENDING`/`UNMATCHED`, dan pasang `UNIQUE NULLS NOT DISTINCT` / indeks parsial `WHERE bmkg_event_id IS NULL` (PostgreSQL `16.16`).
- [ ] Aktifkan *ingest* `public.geomagnetic_space_weather_daily` (`0` baris) dan arsip *waveform* 1 Hz sebelum mencabut fallback statis `(2.7, -12.0)`.
- [ ] Perbaiki writer `events.peak_probability` (`6` baris `0.0` pada `b1b078` & `d3750a`), lakukan kalibrasi orientasi sensor H/D/Z, dan jalankan evaluasi TSTR pada *holdout* riil.
