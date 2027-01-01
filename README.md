# PIMES V9.5-R — Arsip Eviden Disertasi Bab IV & Sandbox Riset Sintetis

Repositori ini berisi **arsip bersih bebas kredensial** dari paket eviden Bab IV, diagram blok arsitektur sistem (PNG 300 DPI / SVG / PDF), hasil pengujian permintaan penguji (Tugas A–D), snipet DOCX siap cetak, serta **sandbox riset sintetis terisolasi** untuk **PIMES V9.5-R** (*Precursor Intelligence & Multi-station Evaluation System*).

> **Catatan Keamanan:** Riwayat repositori warisan (`DeployPrecursor`) **tidak** diunggah ke repositori ini karena pemindaian pra-push mendeteksi 1 kecocokan pola kredensial (`PGPASSWORD`) pada skrip lama (`laws/phase4_deployment/verify_db_records.sh:11`). Seluruh berkas dalam repositori ini telah lolos pemindaian rahasia dengan `SECRET_SCAN_HITS = 0`.

## Guardrail Sistem (`[FAKTA TERVERIFIKASI]`)
- `M0_QUORUM_THRESHOLD = 4` (`quorum >= 4`) pada `case_analysis_engine.py:18` dan `spatiotemporal_coherence.py:25`.
- `notification_dispatcher.py:48` mempertahankan `payload = {"chat_id": channel_id, "text": tg_text, "parse_mode": "HTML"}`.
- `WRN_HIST_20260901_0901001 = 0` baris pada `public.warnings`.
- `CRNN_ACTIVE_COUNT = 0` (CRNN Bridge terisolasi penuh dari otoritas kuorum formal).

## Struktur Repositori
- `laporan/paket_uji_penguji_ad_v95r/` — Paket pengujian penguji A–D (`MANIFES_UJI_PENGUJI_AD.md`, SHA-256: `3bcacbe67dbe0231380ff0a9870eda7dfca0565cfa006aa47843b16310c75e3e`).
- `laporan/paket_eviden_bab4_v95r/` — Grafik korelasi dua lapis/LOCO & stratifikasi WGTM (`MANIFES_PAKET_BAB4_V95R.md`, SHA-256: `01281326b88739ebe1d1d7cd7996a7db62f5faea0bacfcdfde536de212106eec`).
- `laporan/paket_korelasi_magnitudo_anomali_v95r/` — Snipet DOCX & grafik 4-panel magnitudo vs. anomali data.
- `laporan/paket_korelasi_azimuth_anomali_v95r/` — Snipet DOCX & grafik 3-panel kelayakan/uji unit sirkular azimuth.
- `laporan/diagram_sistem_pimes_v95r/` — Diagram blok arsitektur 5-lapis (PNG 300 DPI, SVG, PDF).
- `laporan/narasi_disertasi/` — Naskah & addendum teknis (`00`–`05`).
- `research_synthetic_sandbox/` — Sandbox riset sintetis terisolasi + kalibrasi COI/ECE (`MANIFES_SANDBOX_SINTETIS.md`, SHA-256: `5671caac91e2896795ee65b0610edb5956209ab4355c84c7d51caff09fe4d659`).

## Item Terbuka (`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`)
- `pg_dump` + SHA-256 `public.warning_ground_truth_matches`, deduplikasi `PENDING`/`UNMATCHED`, dan `UNIQUE NULLS NOT DISTINCT` / indeks parsial `WHERE bmkg_event_id IS NULL` (PostgreSQL `16.16`).
- Aktivasi *ingest* `public.geomagnetic_space_weather_daily` (0 baris) dan arsip *waveform* 1 Hz sebelum mencabut fallback statis `(2.7, -12.0)`.
- Perbaikan writer `events.peak_probability` (6 baris `0.0` pada `b1b078` & `d3750a`).
- Evaluasi TSTR & kalibrasi probabilitas pada *holdout* riil terkalibrasi.
