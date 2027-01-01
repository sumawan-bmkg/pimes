# Manifes Paket Eviden Disertasi — PIMES V9.5-R

`[FAKTA TERVERIFIKASI]`  
**Waktu Pembangkitan Manifes:** `2026-12-01 14:32:43+08:00`  
**Sumber Data:** Host `bmkg@10.20.229.43` (basis data `pocc`, antarmuka publik `https://pimes.online/case-analysis`)  
**Total Artefak Terindeks:** `32` berkas (CSV manifes: [tabel/manifes_artefak_disertasi.csv](./tabel/manifes_artefak_disertasi.csv))

## Ringkasan Verifikasi Kepatuhan & Keamanan
- Guardrail kuorum: `quorum >= 4` / `M0_QUORUM_THRESHOLD = 4` (`GREATEST(4, ...)` pada `v_formal_warning_candidates`).
- Baris ke-48 `/opt/pimes/laws/runtime/notification_dispatcher.py`: `payload = {"chat_id": channel_id, "text": tg_text, "parse_mode": "HTML"}`.
- Integritas `public.warnings`: **81 baris**, `WRN_HIST_20260901_0901001 = 0`.
- Pemetaan tanggal aktual `public.case_analysis`: **94 baris** tersebar pada **76 `event_date` unik** (`2026-01-08` s.d. `2026-12-01`) vs **32 `analysis_date` unik** (`53` backfill `HISTORICAL` memiliki `analysis_date=2026-11-30` dengan `events.created_at` pada `2026-01-08` s.d. `2026-09-14`, cocok `53/53` dengan `bmkg_earthquakes.event_time_utc`).
- Naskah narasi ilmiah lengkap tersimpan pada [laporan_lengkap_disertasi.md](./laporan_lengkap_disertasi.md) dan folder khusus [narasi_disertasi/00_ringkasan_dan_panduan_naskah.md](./narasi_disertasi/00_ringkasan_dan_panduan_naskah.md).

## Daftar Artefak & Hash SHA-256

| Kategori | Path Relatif | Ukuran (Byte) | SHA-256 | Status |
| --- | --- | ---: | --- | --- |
| Laporan / Dataset | [analisis_53_event_gempa.md](./analisis_53_event_gempa.md) | 10803 | `9c60372af091e48b4c54534bff7792cd0f876b80a757b8d7a94877bdcbfb6040` | VERIFIED_NONEMPTY |
| Laporan / Dataset | [daftar_53_event_dan_anomali.md](./daftar_53_event_dan_anomali.md) | 9716 | `ca60a4ae8cb362fe933c5da201a39b6b9165abe93765e8ea311d6cec4af2c193` | VERIFIED_NONEMPTY |
| Log Ter-Sanitasi | [eviden/audit_db.txt](./eviden/audit_db.txt) | 3511 | `641278c775d38810d4431b88ed42f73fd9ae95c363f3d718f688bcccf607c228` | VERIFIED_NONEMPTY |
| Log Ter-Sanitasi | [eviden/audit_env.txt](./eviden/audit_env.txt) | 438 | `149cd98c94dd799038e43735a769b506ccf1b03eda7806380c419fc21832e9f5` | VERIFIED_NONEMPTY |
| Log Ter-Sanitasi | [eviden/audit_service.txt](./eviden/audit_service.txt) | 8410 | `32faf226b10e90f4c4c276b93dd71e860a7e766df610e62bcbf480f0d0acdf23` | VERIFIED_NONEMPTY |
| Log Ter-Sanitasi | [eviden/case_analysis_e2e_verification.log](./eviden/case_analysis_e2e_verification.log) | 2581 | `c9bbcee54466bf510467c51798850f02b345c5b4ce56df56da0a9097cc5f8c55` | VERIFIED_NONEMPTY |
| Log Ter-Sanitasi | [eviden/event_date_summary.txt](./eviden/event_date_summary.txt) | 578 | `5fbc37831697186da4c2eb045d478f293ac315e85d4551086a7d4f7e18b3ffe6` | VERIFIED_NONEMPTY |
| Log Ter-Sanitasi | [eviden/python_compile.txt](./eviden/python_compile.txt) | 974 | `636a3f2bc2d9de6052b7fccf2e93c345f50b059467c0e6c2caa7ef308a157e16` | VERIFIED_NONEMPTY |
| Log Ter-Sanitasi | [eviden/service_status.txt](./eviden/service_status.txt) | 197 | `71b27264c1dbe50f5275f688dfe3b54f01f0ad86831c0a452e4d30d4d37b6610` | VERIFIED_NONEMPTY |
| Log Ter-Sanitasi | [eviden/sweep.txt](./eviden/sweep.txt) | 330 | `858320d9bd702863d8fa85d8467fd550830530450d9af7b2bc086da711dadc73` | VERIFIED_NONEMPTY |
| Log Ter-Sanitasi | [eviden/warnings_summary.txt](./eviden/warnings_summary.txt) | 152 | `cb615362390739cc37103e9c88f98131bc1e2056462b277e354c6d9fbf9b6a05` | VERIFIED_NONEMPTY |
| Visualisasi | [gambar/arsitektur_deteksi_guardrail_v95r.png](./gambar/arsitektur_deteksi_guardrail_v95r.png) | 461281 | `2f06a6c4262f34d760e3dfb80420d9387525353e3b59c0345eed84391159d1c2` | VERIFIED_NONEMPTY |
| Visualisasi | [gambar/arsitektur_deteksi_guardrail_v95r.svg](./gambar/arsitektur_deteksi_guardrail_v95r.svg) | 161262 | `ba944d16dbbf773664f601c19c09f502efc557e9506e55f942905d92fa0d1ef8` | VERIFIED_NONEMPTY |
| Visualisasi | [gambar/distribusi_case_analysis_per_tanggal.png](./gambar/distribusi_case_analysis_per_tanggal.png) | 456021 | `2e6c93ff4f2158b21752c7a2adb78884051bd08fa495810852b1e85463c29508` | VERIFIED_NONEMPTY |
| Visualisasi | [gambar/m0_candidates_comparison.png](./gambar/m0_candidates_comparison.png) | 131642 | `dc5412b2055252e2aafc52d396f9711a37f1b1f300e054e3289fe55fab4b22c4` | VERIFIED_NONEMPTY |
| Visualisasi | [gambar/perbandingan_koherensi_cnn_gnn.png](./gambar/perbandingan_koherensi_cnn_gnn.png) | 276823 | `25c6f46840ffd412558a864bd2ed6d1cde4db2777e28adb272024493b6fa0872` | VERIFIED_NONEMPTY |
| Visualisasi | [gambar/sweep_p_peak_quorum4.png](./gambar/sweep_p_peak_quorum4.png) | 131683 | `df27d858b75c66f0e707450aea95a621fa70b844da3785d6921e9b7c255cfcca` | VERIFIED_NONEMPTY |
| Laporan / Dataset | [laporan_lengkap_53_event_pimes.md](./laporan_lengkap_53_event_pimes.md) | 10085 | `363654dec990c483f2e26a502fc94b38029a35245c6268d679f357bdf538a83e` | VERIFIED_NONEMPTY |
| Laporan / Dataset | [laporan_lengkap_disertasi.md](./laporan_lengkap_disertasi.md) | 24930 | `5127b831b874e0d853f44490a24d4282827a1cce573b18c7c620a0354e007017` | VERIFIED_NONEMPTY |
| Narasi Disertasi | [narasi_disertasi/00_ringkasan_dan_panduan_naskah.md](./narasi_disertasi/00_ringkasan_dan_panduan_naskah.md) | 4800 | `c4802cb0c85be9e20224f0444bbb5cb60162bccaa5f0ccdfdb534036f6a53383` | VERIFIED_NONEMPTY |
| Narasi Disertasi | [narasi_disertasi/01_sistem_pimes_arsitektur_basis_data_dan_tata_kelola.md](./narasi_disertasi/01_sistem_pimes_arsitektur_basis_data_dan_tata_kelola.md) | 18441 | `ad23c981c8a2a2b6f352a036bb103b3b560795a12d46d4fc73d0d14a8f0c679c` | VERIFIED_NONEMPTY |
| Narasi Disertasi | [narasi_disertasi/02_alur_end_to_end_raw_data_hingga_analisis_prekursor.md](./narasi_disertasi/02_alur_end_to_end_raw_data_hingga_analisis_prekursor.md) | 17639 | `9041575286e04592b87298b374027a9c3b23698d68aa9ce7f7140da7acdbe41a` | VERIFIED_NONEMPTY |
| Laporan / Dataset | [ringkasan_53_event_gempa.csv](./ringkasan_53_event_gempa.csv) | 10805 | `2a6151d9cbc755eccc139369928457bd0e6340d4665576d4ba529d7322d52e75` | VERIFIED_NONEMPTY |
| Tabel / CSV | [tabel/candidates.csv](./tabel/candidates.csv) | 612 | `07fc0b9e95c1f0c7d2a61c396dbc9d8f699e4dc88362ccb49e8bcb8a10a94533` | VERIFIED_NONEMPTY |
| Tabel / CSV | [tabel/candidates.md](./tabel/candidates.md) | 770 | `f1a1a52a5372e7c4d93506bcff7247398757da78782ab2eaef6d71925dc248dc` | VERIFIED_NONEMPTY |
| Tabel / CSV | [tabel/case_analysis_date_distribution.csv](./tabel/case_analysis_date_distribution.csv) | 1539 | `3e0c93d47ca789784db460ff4707047a2c230f4fcbf22e461973da777a065d72` | VERIFIED_NONEMPTY |
| Tabel / CSV | [tabel/case_analysis_event_date_distribution.csv](./tabel/case_analysis_event_date_distribution.csv) | 5235 | `15be0f2454d133aa2caada05925751779654589c71b803967ea8b25cd54c9d05` | VERIFIED_NONEMPTY |
| Tabel / CSV | [tabel/case_analysis_event_date_mapping.csv](./tabel/case_analysis_event_date_mapping.csv) | 12103 | `8ba02420993a49c6d1b98eb16ab31ebbe3fd956466f963ab97f3426154f83f8b` | VERIFIED_NONEMPTY |
| Tabel / CSV | [tabel/endpoint_verification_status.csv](./tabel/endpoint_verification_status.csv) | 1364 | `6678e8592767703adc6c9695c7fce548dd2a67dfb552e29b240205e4bf4b51ab` | VERIFIED_NONEMPTY |
| Tabel / CSV | [tabel/events_summary_by_state.csv](./tabel/events_summary_by_state.csv) | 273 | `8fb525ecd79f29e8849d5c0bb021e8d975d5b963d1213ebfbcb40b86a73c5298` | VERIFIED_NONEMPTY |
| Tabel / CSV | [tabel/spatiotemporal_case_samples.csv](./tabel/spatiotemporal_case_samples.csv) | 1474 | `22cea4e849d2fb227271d15fff0b79bb41b0283629cbe3c6c62d842983ab0f79` | VERIFIED_NONEMPTY |
| Tabel / CSV | [tabel/warnings_summary_by_level_state.csv](./tabel/warnings_summary_by_level_state.csv) | 297 | `24765ee7f1cc990afce9e49379662895323eb518a1eff0d25defd97339324e9b` | VERIFIED_NONEMPTY |

---

## Sinkronisasi Rilis GitHub, Profil `v1.0`/`v2.0`, & Remediasi WGTM (`2027-01-01`)

- **Base HEAD `main`:** `d9d38223f5092a331fb84a60854a9675007136dd` (`https://github.com/sumawan-bmkg/pimes.git`)
- **Tag Rilis Terverifikasi (`[FAKTA TERVERIFIKASI]`):**
  - `v9.5-r-sidang-20270101` (`5e39ff72a4dd87ada6b173ddb71f1820a5e236fa`)
  - `v1.0-peak-0.75` (`5a010385b7a031edd1c3ec37e8c3c6c89c8d7674`) — `config/releases/v1.0.yaml` (`peak_threshold: 0.75`, SHA-256: `50341506bb27505e9227b1f32cdecd92778f6a19a1e9786d9a33ca1e131db154`)
  - `v2.0-peak-0.60` (`382ceae78ec934f952797905f1bb8ac634009548`) — `config/releases/v2.0.yaml` (`peak_threshold: 0.60`, SHA-256: `0d00e4cd2eac153ad0c216b95161fd531c6404e391775b57a19b967f8ef679e4`)
- **Cabang Backup Terenkripsi:**
  - `backup/encrypted-v95r-20270101T081945Z` (`6abb68b2043c0da30830363b10e6ad8a86464174`) — utuh, tidak ditimpa.
  - `backup/encrypted-v1-v2-20270101` — bundel profil `v1.0`/`v2.0` & manifes terenkripsi AES-256-CBC PBKDF2 (*keyfile* di luar Git).
- **Guardrail Aktif (`[FAKTA TERVERIFIKASI]`):**
  - `M0_QUORUM_THRESHOLD = 4` (`case_analysis_engine.py:18`, `spatiotemporal_coherence.py:25`)
  - `notification_dispatcher.py:48`: `payload = {"chat_id": channel_id, "text": tg_text, "parse_mode": "HTML"}`
  - `warnings = 81`, `WRN_HIST_20260901_0901001 = 0`, `CRNN_ACTIVE_COUNT = 0`.
- **Remediasi `public.warning_ground_truth_matches` (`2027-01-01T09:26:40Z`, `[FAKTA TERVERIFIKASI]`):**
  - `36.043` → `201` baris (`35.842` baris duplikat `bmkg_event_id IS NULL` dihapus; `MATCHED = 129 / 14` unik utuh, `PENDING = 61`, `UNMATCHED = 11`).
  - Constraint baru: `UNIQUE NULLS NOT DISTINCT (warning_id, bmkg_event_id)` (kompatibel `ON CONFLICT` di `pimes_ground_truth_engine.py:291`).
  - Pre-dump SHA-256: `35d2209b079949ca24bec5b026059f00c91994cc3cb2c9f8c54fcc82ceec8899` (`740.760` B); Post-dump SHA-256: `ef02d4ce0e0b240c81dc8e17d6b091135003104ccf93ddd8874d44c6c646f6d0` (`21.281` B).
- **Item Terbuka (`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`):**
  - Pantau 1 siklus `pimes-ground-truth.timer` berikutnya untuk memastikan tidak ada pertumbuhan duplikat `NULL`.
  - `geomag_rows = 0` (fallback statis `(2.7, -12.0)` masih di `laws_stlaf_production_runner.py:89–91`).
  - `waveform_1hz = 0` & kalibrasi orientasi H/D/Z untuk korelasi sirkular azimuth.
  - `6` baris `events.peak_probability = 0.0` (`3` di `b1b078`, `3` di `d3750a`).
  - Evaluasi TSTR & kalibrasi probabilitas pada *holdout* riil terkalibrasi.