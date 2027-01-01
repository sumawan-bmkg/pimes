# Sandbox Riset Sintetis Terisolasi — PIMES V9.5-R

**Status Isolasi:** Terpisah penuh dari PostgreSQL `pocc`, `/opt/pimes`, `M0_QUORUM_THRESHOLD = 4`, dan `notification_dispatcher.py:48` (`parse_mode: "HTML"`). **DILARANG** menulis data sintetis ke `public.bmkg_earthquakes`, `public.events`, `public.warnings`, atau `public.warning_ground_truth_matches`.

## 1. Konfirmasi Batas Data Read-Only (`2026-12-30T01:50:11Z`, `[FAKTA TERVERIFIKASI]` & `[TEMUAN/ANOMALI]`)
- Guardrail utuh: `M0_QUORUM_THRESHOLD = 4` (`case_analysis_engine.py:18`, `spatiotemporal_coherence.py:25`), `parse_mode: "HTML"` (`notification_dispatcher.py:48`), `WRN_HIST_20260901_0901001 = 0`.
- `bmkg_earthquakes = 2.209`, `warnings = 81`, `events = 4.253`, `case_analysis = 94`, `CRNN_ACTIVE = 0`.
- `warning_ground_truth_matches = 34.822` (`MATCHED = 129 / 14` unik, `PENDING = 16.738`, `UNMATCHED = 17.955`; `0` FK masuk, `0` dependent view; kebocoran `NULL != NULL` masih aktif).
- `geomagnetic_space_weather_daily = 0` baris, `waveform_1hz_tables = 0`, `predictions.azimuth != 0` = `3.472 / 222.765` (`1,56%`), `b1b078_zero_peak = 3`, `d3750a_zero_peak = 3`.
- Fallback statis `(2.7, -12.0)` pada `laws_stlaf_production_runner.py:89–91` dikunci sebagai `[TEMUAN/ANOMALI]` hingga *ingest* aktif terverifikasi.

## 2. Arsitektur 3-Lapis Conditional Generative Model (Sandbox)
1. **Tier 1 (Baseline Wajib — Aktif Unit Test):** Residual berbasis fisika ULF 3-komponen (H/D/Z) dengan prior rasio polarisasi `Z/H`.
2. **Tier 2 (Spesifikasi):** Conditional Diffusion (1D/2D CWT scalogram) dengan vektor kondisi `[magnitude_norm, kp_norm, dst_norm, ddst_dt_norm, regime_id]` untuk ekor jarang / magnitudo besar.
3. **Tier 3 (Spesifikasi Pembanding):** Conditional TimeSeries GAN + *spectral/wavelet loss* (catatan risiko *mode collapse* pada kelas jarang).

## 3. Draf Paragraf Bab IV (Siap Tempel)
> Untuk mengatasi ketimpangan kelas (*class imbalance*) dan keterbatasan jumlah kejadian unik (`n = 14` gempa `MATCHED`) tanpa mencemari basis data operasional `pocc`, penelitian ini menyiapkan kerangka riset sintetis terisolasi (`research_synthetic_sandbox/`). Kerangka ini memadukan generator residual fisika H/D/Z sebagai *baseline*, spesifikasi *Conditional Diffusion* berbasis skalogram CWT untuk distribusi ekor jarang, serta pembanding *cGAN* bersyarat yang dibatasi oleh *pre-training gate* cuaca antariksa (*quiet/moderate/storm*), kendali *Cone of Influence* (COI), *clamping* penalti `[0, 1]`, dan pemisahan klaster *leave-one-cluster-out* (LOCO). Seluruh keluaran sintetis hanya diposisikan sebagai **pengujian ketahanan metodologis** di luar jalur kuorum formal (`M0_QUORUM_THRESHOLD = 4`); pelatihan penuh menggunakan data riil tetap ditunda (`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`) hingga `public.geomagnetic_space_weather_daily` (`0` baris) dan arsip *waveform* 1 Hz tersedia.

## 4. Checklist Pasca-Sidang (`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`)
- [ ] `pg_dump -Fc` + SHA-256 `public.warning_ground_truth_matches`.
- [ ] Deduplikasi terkendali `PENDING` (`16.738`) / `UNMATCHED` (`17.955`) dan pemasangan `UNIQUE NULLS NOT DISTINCT` / indeks parsial `WHERE bmkg_event_id IS NULL` (PostgreSQL `16.16`).
- [ ] Aktifkan *ingest* `public.geomagnetic_space_weather_daily` dan arsip *waveform* 1 Hz.
- [ ] Perbaiki writer `events.peak_probability` (6 baris `0.0` pada `b1b078` & `d3750a`).
- [ ] Sinkronisasi akhir `d:\opt\pimes\laporan\MANIFES_EVIDEN_DISERTASI.md`.
