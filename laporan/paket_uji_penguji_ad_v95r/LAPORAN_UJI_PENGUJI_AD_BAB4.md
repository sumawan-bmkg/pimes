# Laporan Pengujian Empat Permintaan Penguji (Tugas A–D) — PIMES V9.5-R

**Waktu Audit (UTC):** `2026-12-29T23:47:57Z`  
**Host / DB:** `bmkg@precursor` (`10.20.229.43`), `PostgreSQL 16.16`, DB `pocc` (mode *read-only*, nol mutasi DB, nol perubahan kode produksi)

## 1. Guardrail & Konfirmasi Snapshot (`[FAKTA TERVERIFIKASI]` & `[TEMUAN/ANOMALI]`)
- `notification_dispatcher.py:48`: `payload = {"chat_id": channel_id, "text": tg_text, "parse_mode": "HTML"}`
- `M0_QUORUM_THRESHOLD = 4` di `case_analysis_engine.py:18` dan `spatiotemporal_coherence.py:25`; `WRN_HIST_20260901_0901001 = 0`.
- `bmkg_earthquakes = 2.209` (`2.147` pra-Desember + `62` Desember), `warnings = 81`, `events = 4.253`, `case_analysis = 94`.
- **`[TEMUAN/ANOMALI]` Pertumbuhan langsung duplikasi:** `warning_ground_truth_matches` naik dari `34.767` (`23:39:26Z`) menjadi **`34.778`** (`23:47:57Z`), tepat **`+11` baris `UNMATCHED`** (`17.900` → **`17.911`** = 1 salinan baru per `warning_id` unik akibat `NULL != NULL` pada `UNIQUE (warning_id, bmkg_event_id)`). `0` FK masuk dan `0` dependent view.

## 2. Ringkasan Tugas A–D
- **Tugas A (Error Azimuth):** Uji unit `circular_error_deg` `[0°, 180°]`, `axial_error_deg` `[0°, 90°]`, dan *resultant vector length* `R ∈ [0, 1]` seluruhnya **PASS**. Namun pada DB `pocc`, `predictions.azimuth != 0` hanya `3.472 / 222.621` (`1,56%`), `anomaly_registry.dca_direction_deg` hanya `1` baris non-null, `oaf_evidence.dca_direction` konstan (`1` nilai unik), dan *waveform* 1 Hz = `0` tabel. Status: **`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`** (dikunci sebagai analisis sensitivitas).
- **Tugas B (Geomagnetic Penalty Loss):** Uji normalisasi `Kp_norm`, `Dst_norm`, `L_geomag = α·Kp_norm + (1−α)·Dst_norm + β·L_gap`, dan *warm-up* `λ_t` seluruhnya **PASS** (terkunci `[0, 1]`). **`[TEMUAN/ANOMALI]`** `public.geomagnetic_space_weather_daily = 0` baris dan `get_latest_cosmic_indices()` mengembalikan nilai statis `(2.7, -12.0)` (`Kp_norm = 0.300`, `Dst_norm = 0.048`, `L_geomag = 0.174`).
- **Tugas C (CRNN Bridge):** Audit `/opt/pimes` mengonfirmasi `CRNN_ACTIVE_COUNT = 0` dan `CRNN_ALL_COUNT = 0`; workspace lokal `d:\opt\pimes` memiliki `0` berkas kode `*crnn*`. CRNN Bridge terpisah sepenuhnya dari otoritas kuorum `M0_QUORUM_THRESHOLD = 4`.
- **Tugas D (Akurasi Magnitudo Dua Lapis + LOCO):** Pada `n = 14` gempa unik, korelasi terhadap `lead_h` (`ρ = +0.092614, p = 0.752840`), `dist_km` (`ρ = +0.297686, p = 0.301291`), `warn_prob` (`ρ = -0.044594, p = 0.879681`), dan `e_fused_prob` (`n = 12, ρ = -0.446018, p = 0.146136`) seluruhnya tidak signifikan. Anomali `e_peak_prob` (`MWU p = 0.028389*`, `ρ = -0.534369, p = 0.049007*`) disebabkan murni oleh `6` baris `events.peak_probability = 0.0` (`3` di `b1b078` + `3` di `d3750a`).

## 3. Daftar Item `[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`
- `pg_dump` + SHA-256 `public.warning_ground_truth_matches`
- Deduplikasi terkendali `PENDING` (`16.738`) & `UNMATCHED` (`17.911`)
- Penerapan `UNIQUE NULLS NOT DISTINCT` / indeks parsial `WHERE bmkg_event_id IS NULL` (PostgreSQL `16.16`)
- Pengaktifan *ingest* `public.geomagnetic_space_weather_daily` sebelum mencabut fallback `(2.7, -12.0)`
- Sinkronisasi akhir `d:\opt\pimes\laporan\MANIFES_EVIDEN_DISERTASI.md`
