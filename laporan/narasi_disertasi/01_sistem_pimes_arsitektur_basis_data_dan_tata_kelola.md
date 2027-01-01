# Bagian A — Arsitektur Menyeluruh, Basis Data, Layanan Web, Notifikasi & Tata Kelola Sistem PIMES V9.5-R

**Rujukan Utama:** [laporan_lengkap_disertasi.md](../laporan_lengkap_disertasi.md)  
**Host Produksi Teraudit:** `bmkg@10.20.229.43` (`bmkg@precursor`, direktori `/opt/pimes`, basis data PostgreSQL `pocc`)  
**Antarmuka Publik:** `https://pimes.online/case-analysis`

---

## 1. Falsafah Desain & Pemisahan Otoritas `[FAKTA TERVERIFIKASI]`

**Precursor Intelligence & Monitoring Evaluation System (PIMES V9.5-R)** dirancang sebagai sistem pemantauan dan evaluasi ilmiah prekursor gempa bumi berbasis observasi geomagnetik *ultra-low frequency* (ULF) pada jaringan stasiun magnet bumi Badan Meteorologi, Klimatologi, dan Geofisika (BMKG). Prinsip rekayasa fundamental yang membedakan PIMES V9.5-R dari purwarupa eksperimental adalah pemisahan keras (*strict separation of concerns*) antara tiga domain otoritas:

1. **Inti Ilmiah Beku (*Frozen Scientific Core*):** Penyandi representasi neural **LAWS** (`v8_supcon_merged.onnx` / `laws-v9.5-champion`) bersama kalibrasi aktivitas stasiun **ST-LAF** (`STLAF_V1_CONSENSUS_FROZEN`) dilindungi dengan verifikasi integritas SHA-256 pada `/opt/pimes/web/case_analysis_engine.py`:
   - `EXPECTED_LAWS_HASH = "57085b6850a87d74361177d1142e3d4f6865d5c835e27b9e9776292e7b8da818"`
   - `EXPECTED_STLAF_HASH = "4b28193b21be66745344f1d1cbd10258fcc079996b811432cd2ee61db52389e9"`
   - `EXPECTED_REGISTRY_HASH = "a5c7fdc56608527c446b16844b5afcc261dec8284d6cd4611d3c5fef65ed3324"`
   - `EXPECTED_PRIORS_HASH = "2dfd6133086a93f322db1a396fe1566d1771e4a5bed972ad5090db8b1ad89015"`
2. **Otoritas Keputusan Tunggal (*M0 Sole Warning Authority*):** Promosi anomali menjadi peringatan formal hanya diizinkan oleh gerbang **M0** dengan syarat konjungtif $P_{\text{peak}} \ge 0{,}75$ (`M0_FORMAL_THRESHOLD = 0.75`) dan konsensus multi-stasiun $\text{quorum} \ge 4$ (`M0_QUORUM_THRESHOLD = 4`). Sub-sistem paralel seperti **OAF** (*Observability-Aware Fusion*) berlabel eksplisit `SHADOW_ONLY (ZERO WARNING AUTHORITY)`, dan modul **Spatiotemporal Coherence / CNN-GNN** berlabel `SUPPORTING_ENRICHMENT_ONLY (M0_REMAINS_SOLE_AUTHORITY)`.
3. **Lapisan Penyajian & Forensik *Read-Only*:** Antarmuka web `https://pimes.online/case-analysis` dan seluruh endpoint `GET /api/v2/case-analysis/*` beroperasi tanpa mutasi basis data (*zero-mutation GET*). Operasi tulis ke `public.case_analysis*` diisolasi ke fungsi `_persist_case_analysis_snapshot()` yang hanya dipicu secara eksplisit melalui metode `POST`.

![Arsitektur Deteksi dan Guardrail PIMES V9.5-R](../gambar/arsitektur_deteksi_guardrail_v95r.png)

---

## 2. Topologi Layanan `systemd` & Orkestrasi Berjadwal `[FAKTA TERVERIFIKASI]`

Berdasarkan inspeksi `systemctl list-units 'pimes*'` dan `systemctl list-timers 'pimes*'` pada `2026-12-01 13:22 WIB`, lingkungan produksi PIMES V9.5-R terdiri atas **5 daemon *long-running***, **13 unit *oneshot* terjadwal melalui *timer***, serta unit kontrol bayangan Fase 4:

### 2.1 Layanan Aktif Berkelanjutan (*Active Running Daemons*)

| Unit `systemd` | Entrypoint & Lingkungan Eksekusi | Port / Fungsi Operasional |
| --- | --- | --- |
| `pimes-web.service` | `/opt/pimes/laws/runtime/.venv/bin/python -m uvicorn app:app --host 0.0.0.0 --port 8080` (`WorkingDirectory=/opt/pimes/web`) | Portal web utama & API v2 (`https://pimes.online`), termasuk *Case Analysis Center* dan *M0 Warning Center* |
| `pimes-api.service` | `/home/bmkg/miniconda3/envs/pimes-prod/bin/uvicorn api:app --host 127.0.0.1 --port 8000` (`WorkingDirectory=/opt/pimes/laws/runtime`) | API runtime V2 terintegrasi *RuntimeKernel* (`/latest`, `/statistics`, `/batches`, `/predictions`, `/kernel_status`) |
| `pimes-runtime.service` | `/home/bmkg/miniconda3/envs/pimes-prod/bin/python scheduler.py` (`WorkingDirectory=/opt/pimes/laws/runtime`) | Orkestrator siklus inferensi runtime berkala |
| `pimes-telegram-worker.service` | `/usr/bin/python3 /opt/pimes/telegram_outbox_worker.py --daemon --interval 10` (`WorkingDirectory=/opt/pimes`) | Pekerja antrean *transactional outbox* Telegram (interval polling 10 detik) |
| `pimes-dashboard.service` | `streamlit run app/dashboard_v95_defense.py --server.port 8501 --server.address 0.0.0.0 --server.headless true` | Dasbor evaluasi pertahanan V9.5 berbasis Streamlit pada port `8501` |
| `pimes-phase4-shadow.service` | `/opt/pimes/venv/bin/python3 /opt/pimes/laws/audit/phase4_production_daemon_runner.py` | Daemon telemetri bayangan MAGNITU Fase 4 (`PUBLIC_WARNING=HARD_DISABLED`) |

### 2.2 Timer & Pekerjaan Terjadwal (*Scheduled Timers*)

Sistem menjalankan **13 timer `systemd` aktif** dengan kadensi bertingkat:
- **Setiap 5 menit:** `pimes-watchdog.timer` → `pimes-watchdog.service` (pemulihan mandiri).
- **Setiap 10 menit:** `pimes-intelligence.timer` → `pimes-intelligence.service` (`/opt/pimes/laws/runtime/laws_stlaf_production_runner.py`, jalur utama LAWS + ST-LAF + fusi klaster ke `predictions` dan `fused_events`).
- **Setiap 15 menit:** `pimes-phase4-qualification.timer` (evaluasi *Qualification Clock* Fase 4.2.3 *read-only*) dan `pimes-system-health.timer` (auditor kesehatan sistem *read-only*).
- **Setiap 30 menit:** `pimes-ground-truth.timer` → `/opt/pimes/runtime/pimes_ground_truth_engine.py` (pencocokan katalog gempa BMKG).
- **Setiap 1 jam:** `pimes-inference.timer` → `/opt/pimes/apps/run_all_stations.py`, `pimes-cge-evidence.timer`, dan `pimes-cge-hourly.timer`.
- **Harian & Bulanan:** `pimes-daily-cycle.timer` (`00:05 WIB`), `pimes-daily-evidence.timer` (`00:15 WIB`), `pimes-cge-daily.timer` (`00:15 WIB`), `pimes-live-daily.timer` (`05:00 WIB`), dan `pimes-monthly-evidence.timer` (tanggal 1 pukul `01:00 WIB`).

*(Catatan temuan terkait unit berstatus `failed` dicatat pada Bagian 7 / Temuan & Anomali).*

---

## 3. Topologi Jaringan 24 Stasiun Kanonik BMKG `[FAKTA TERVERIFIKASI]`

Berdasarkan `/opt/pimes/config/canonical_station_registry.json`, `/opt/pimes/web/case_analysis_engine.py`, dan `laws_stlaf_production_runner.py`, PIMES memantau jaringan **24 stasiun magnetometer fluxgate tri-aksial** (komponen `H`, `D`, `Z` pada `sampling_rate_hz = 1`) yang diklasifikasikan berdasarkan kesiapan aliran data aktual:

1. **`CANONICAL_24_STATIONS` (24 stasiun):** `ALR, LUT, LWK, PLU, AMB, TRT, GTO, SMI, TND, YOG, TNT, TRD, CLP, SRO, SKB, SRG, LPS, LWA, KPY, JYP, SCN, GSI, MLB, SBG`.
2. **`DATA_READY_13_STATIONS` (`EVALUABLE` / `CONTINUOUS_MONITORING`, 13 stasiun):** `ALR, AMB, CLP, GTO, LPS, LUT, LWK, MLB, PLU, SKB, TNT, TRT, YOG`.
3. **`DATA_UNAVAILABLE_11_STATIONS` (`AWAITING_INTEGRATION`, 11 stasiun):** `GSI, JYP, KPY, LWA, SBG, SCN, SMI, SRG, SRO, TND, TRD`. Di antara 11 stasiun ini, **`SRG` dan `KPY`** ditetapkan sebagai `FORENSIC_CONTROL_STATIONS` (`CONTROL_ONLY` / `CONTROL_BENCHMARK`).

Pemisahan status stasiun ini mencegah kekeliruan statistik akibat menganggap stasiun tanpa umpan data (*telemetry outage*) sebagai stasiun tanpa anomali (*false negative*).

---

## 4. Arsitektur Basis Data Relasional (`PostgreSQL pocc`) `[FAKTA TERVERIFIKASI]`

Basis data `pocc` pada skema `public` memuat **38 tabel** dan **16 *view*** (total **54 relasi**). Autentikasi koneksi layanan web `pimes-web.service` (`DB_CONFIG` pada `/opt/pimes/web/app.py`) telah dibersihkan dari *fallback password* yang di-*hard-code* dan mengandalkan berkas `.pgpass` (`chmod 0600`) untuk user `bmkg` tanpa mencetak rahasia ke log aplikasi.

### 4.1 Klaster Tabel Inti & Volume Aktual (`audit_db.txt`, `2026-12-01 10:53:20+07:00`)

| Domain | Tabel Utama | Baris Aktual / Est. | Peran dalam Ekosistem PIMES |
| --- | --- | ---: | --- |
| **Telemetri & Inferensi Per-Stasiun** | `predictions` | ~165.018 (est.) | Hasil inferensi `laws-v9.5-champion` per stasiun (`prediction_uuid`, `probability`, `confidence`, `uncertainty`, `model_version`, `backend='onnx'`, `qc_score`) |
| | `decisions` | ~161.150 (est.) | Keputusan tingkat stasiun (`level`, `triggered_rules` JSONB, `qc_score`) |
| | `pipeline_runs` | ~197.206 (est.) | Audit eksekusi setiap siklus worker (`run_id`, `worker`, `latency_ms`, `processed_files`, `failed_files`) |
| **Fusi & Anomali Multi-Stasiun** | `fused_events` | ~14.941 (est.) | Klaster kejadian multi-stasiun (`event_id`, `fused_probability`, `n_stations`, `stations[]`, `centroid_lat/lon`, `max_distance_km`) |
| | `anomaly_registry` | **12.506** (tepat) | Registri induk anomali dengan `p_peak`, `p_fused`, `quorum`, `stlaf_*`, `oaf_*`, `dca_*`, `m0_status`, `m0_formal_warning`, `gt_match_status`, serta `provenance_status` |
| | `anomaly_station_evidence` | **166.732** (tepat) | Bukti kontribusi per stasiun per `anomaly_id` (`station_score`, `station_weight`, `station_distance_km`, `stlaf_activity`, `role`); bertaut FK ke `anomaly_registry` |
| | `anomaly_stage_trace` | ~3.539 (est.) | Jejak 13 tahap pemrosesan dengan `provenance_hash` per `anomaly_id` |
| | `oaf_evidence` | ~1.501 (est.) | Telemetri bayangan OAF (`e_spatial`, `observability`, `n_eff`, `coverage_250/350/500km`, `spatial_coherence`, `dca_consensus`, `seismicity_prior_value`) |
| **Evaluasi Watch & Persistensi** | `watch_evidence_analysis` | **12.506** (est.) | Skor bukti Watch (`peak/temporal/station/spatial/quality_evidence`, `evidence_score`, `watch_level`, `watch_tier`, `dominant_fraction`, `station_entropy`, `m0_formal_gate_passed`) |
| | `watch_station_features` | ~12.506 (est.) | Fitur agregat stasiun (`unique_station_count`, `dominant_station_fraction`, `station_entropy`, `avg_snr_db`) |
| | `watch_temporal_features` | ~12.506 (est.) | Trajektori temporal (`consecutive_cycles`, `persistence_duration_hrs`, `p_peak_trajectory`, `p_fused_trajectory`) |
| **Event, Peringatan & Kasus Forensik** | `events` | **2.488** (tepat) | Konsolidasi kejadian (`2.278 CLOSED`, `53 HISTORICAL`, `157 NEW`; tanpa `event_time_utc`, menggunakan `created_at` dan `updated_at`) |
| | `warnings` | **81** (tepat) | Peringatan terdaftar (`3 M0/NEW`, `77 WARNING/HISTORICAL`, `1 WARNING/UPDATED`; `0` orphan `event_id`; `WRN_HIST_20260901_0901001 = 0`) |
| | `case_analysis` | **94** (tepat) | Snapshot kasus teraudit (`81` bertaut `warning_id`, `13` tanpa `warning_id`; `0` orphan FK `event_id`; **32** `analysis_date` unik / **76** `event_date` unik) |
| **Ground Truth & Cuaca Antariksa** | `bmkg_earthquakes` | ~2.148 (est.) | Katalog gempa resmi BMKG (`bmkg_event_id`, `event_time_utc`, `latitude`, `longitude`, `depth_km`, `magnitude`, `region`, `raw_payload_hash`) |
| | `warning_ground_truth_matches` | ~5.923 (est.) | Pencocokan `warning_id`/`event_id` ke `bmkg_earthquake_id` (`lead_time_seconds`, `distance_km`, `match_status`) |
| | `pimes_gt_event_coverage` | ~1.828 (est.) | Cakupan evaluasi *ground truth* (`has_prior_warning`, `lead_time_hours`) |
| | `geomagnetic_space_weather_daily` | terisi | Indeks global `kp`, `kp_max`, `dst`, `dst_min` untuk pembedaan badai magnetik |
| **Antrean Notifikasi** | `pimes_telegram_notification_state` | ~13.017 (est.) | *Transactional outbox ledger* Telegram (`dedup_key`, `status`, `retry_count`, `telegram_message_id`) |

### 4.2 Pengerasan *View* `public.v_formal_warning_candidates`

Untuk mencegah manipulasi ambang batas melalui parameter sesi `M0_ALLOW_QUORUM_2`, definisi *view* `public.v_formal_warning_candidates` diperbarui secara eksplisit (`CREATE OR REPLACE VIEW`):

```sql
COALESCE(NULLIF(current_setting('M0_P_PEAK_THRESHOLD'::text, true), ''::text), '0.75'::text)::double precision AS m0_p_peak_threshold,
GREATEST(4, COALESCE(NULLIF(current_setting('M0_QUORUM_THRESHOLD'::text, true), ''::text), '4'::text)::integer) AS m0_quorum_threshold
```

Dengan konstruksi `GREATEST(4, ...)`, *view* menjamin ambang kuorum tidak pernah turun di bawah **4 stasiun** dalam kondisi apa pun.

---

## 5. Subsistem Web & Antarmuka Dashboard (`pimes-web.service`) `[FAKTA TERVERIFIKASI]`

Layanan web utama (`/opt/pimes/web/app.py`, `213.812 byte`) melayani halaman operasional dan analitik (`/`, `/anomalies`, `/warning-center`, `/case-analysis`, `/smart-map`, `/oaf`, `/pvv`, `/scientific-method`, `/audit`, `/evidence`, `/pipeline`, `/operations`). Khusus untuk modul **Case Analysis Center** (`case_analysis_routes.py` dan `case_analysis.html`):

1. **Resolusi `sys.path` & Impor Opsional Aman:** `app.py` menempatkan `/opt/pimes` di indeks `0` `sys.path` sebelum `/opt/pimes/laws` sehingga paket `/opt/pimes/core` tidak terbayangi oleh `/opt/pimes/laws/core`. Modul opsional (`web.oaf_routes`, `core.reporting.oaf_explorer_engine`) diperiksa melalui `importlib.util.find_spec`.
2. **Isolasi Mode *Read-Only* (`Zero-Mutation GET`):**
   - `GET /api/v2/case-analysis/dates`: mengembalikan **335 tanggal** unik (`anomaly_registry`, `daily_reports`, `warnings`, `case_analysis`).
   - `GET /api/v2/case-analysis/cases?date=YYYY-MM-DD`: menggabungkan sumber `public.case_analysis` (`LEFT JOIN warnings`, `events`) dengan kandidat `anomaly_registry`, menormalkan label legacy (`'search'`, `ANM-HIST_20260901_0901001`) melalui `_normalize_case_label()`, dan menyertakan flag `quorum_met`.
   - `GET /api/v2/case-analysis/{case_id}`: hanya menjalankan operasi `SELECT` (terbukti pada uji E2E: jumlah baris `case_analysis` tetap **94** sebelum dan sesudah serangkaian panggilan `GET` lokal maupun publik).
   - `POST /api/v2/case-analysis/{case_id}/persist` dan `POST /api/v2/case-analysis/{case_id}/generate-pdf`: satu-satunya jalur yang memanggil `_persist_case_analysis_snapshot()` atau menghasilkan berkas PDF beserta hash SHA-256.
3. **Pemetaan Geospasial & Ketangguhan Frontend:** `GET /api/v2/case-analysis/{case_id}/map` menghasilkan `FeatureCollection` GeoJSON untuk peta Leaflet. Pada sisi klien (`case_analysis.html`), pemulihan deklarasi `const stations = getSelectedStations().join(',');` dalam `try/catch` serta *null-safe DOM rendering* mengatasi `ReferenceError` yang sebelumnya membuat panel analisis kosong meski endpoint mengembalikan `HTTP 200`.

---

## 6. Subsistem Notifikasi Ganda & *Transactional Outbox* `[FAKTA TERVERIFIKASI]`

Pengiriman notifikasi terisolasi dari jalur inferensi (*strict failure isolation*):

1. **Dispatcher Resmi (`/opt/pimes/laws/runtime/notification_dispatcher.py`):**
   - **Telegram:** Aktif untuk kejadian operasional (`FORMAL WARNING`, `WATCH`, `HISTORICAL`) melalui `https://api.telegram.org/bot<TOKEN>/sendMessage` dengan **baris ke-48 tetap dipertahankan sebagai `payload = {"chat_id": channel_id, "text": tg_text, "parse_mode": "HTML"}`**.
   - **Email Ilmiah:** Dirender murni oleh `email_renderer.py` dan dikirim melalui `email_delivery.py` dengan ledger idempoten (`email_delivery_ledger.json`) **khusus** apabila `is_formal_warning` bernilai benar dan `not is_hist` (kejadian *Watch* dan *Historical* dilewati secara kebijakan standar).
2. **Pekerja *Transactional Outbox* (`/opt/pimes/telegram_outbox_worker.py`):**
   - Antrean pada `public.pimes_telegram_notification_state` di-enqueue secara atomik menggunakan `ON CONFLICT (dedup_key) DO NOTHING`.
   - Daemon (`pimes-telegram-worker.service`) memproses antrean per `10 detik` memakai kueri konkurensi aman `SELECT ... FOR UPDATE SKIP LOCKED` dengan *exponential backoff retry* hingga **5 kali percobaan** dan dukungan lampiran PDF melalui `sendDocument`.

---

## 7. Ringkasan Tata Kelola, Temuan/Anomali & Batas Verifikasi

### 7.1 Kepatuhan Guardrail Terverifikasi `[FAKTA TERVERIFIKASI]`
- `M0_QUORUM_THRESHOLD = 4` terverifikasi pada `case_analysis_engine.py:18`, `spatiotemporal_coherence.py:25`, dan `public.v_formal_warning_candidates`.
- `notification_dispatcher.py:48` terverifikasi mempertahankan `parse_mode: "HTML"`.
- `public.warnings` stabil **81 baris** (`WRN_HIST_20260901_0901001 = 0`), `public.events` **2.488 baris**, `public.case_analysis` **94 baris**, dengan **`0` orphan FK `event_id`**.

### 7.2 Temuan & Anomali Sistem `[TEMUAN/ANOMALI]`
1. **Empat Unit `systemd` Terjadwal Berstatus `failed`:** Inspeksi `systemctl list-units 'pimes*'` pada `2026-12-01 13:22 WIB` mencatat `pimes-cge-evidence.service`, `pimes-cge-hourly.service`, `pimes-live-daily.service`, dan `pimes-monthly-evidence.service` berada pada kondisi `failed` meskipun timer masing-masing aktif `waiting` (hal ini berada di luar cakupan perbaikan dashboard `case-analysis` dan tidak mengganggu `pimes-web.service` maupun `pimes-intelligence.service` yang keluar dengan status `0`).
2. **Duplikasi Nama Fungsi pada `/opt/pimes/web/app.py`:** Ringkasan AST mendeteksi beberapa fungsi dengan nama identik didefinisikan ulang di dalam `app.py` (mis. `api_health` pada L196 & L677; `api_event_detail` pada L969 & L2527; blok `api_pvv_*` pada L1247–1562 & L1608–1917; serta fungsi `api_warnings_*` pada L991–1160 & L3001–3176), yang dalam Python menyebabkan definisi terakhir menimpa (*override*) definisi sebelumnya.
3. **Probe Endpoint `/badai-magnet` Memicu `404 Not Found`:** Log `audit_service.txt` mencatat permintaan `/badai-magnet` dan `/api/v2/badai-magnet/*` menghasilkan `404`, menandakan fitur tersebut tidak terpasang pada router aktif `app.py`.
4. **Ketidakseragaman Ketersediaan Bukti Stasiun & Data `ANM-RETRO-20261017`:** Sebanyak **53 kasus backfill `HISTORICAL`** (`WRN-EQ-2026-*`) tidak memiliki baris `anomaly_station_evidence` (`0` baris), sementara kandidat M0 `ANM-RETRO-20261017` (`quorum = 4`, `p_peak = 0.7725`) memiliki kolom `stations` kosong (`""`) pada `v_formal_warning_candidates`.
5. **Konfigurasi Indeks Kosmik Statis pada `laws_stlaf_production_runner.py`:** Fungsi `get_latest_cosmic_indices(conn)` pada runner produksi saat ini mengembalikan konstanta baseline (`2.7, -12.0`), berbeda dari `apps/run_all_stations.py` yang melakukan `SELECT` langsung ke tabel `cosmic_indices`.

### 7.3 Batas Verifikasi Manual `[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`
1. **Verifikasi Visual Peramban Operator:** Walaupun log server PID `1207374` merekam akses peramban eksternal (`202.90.198.63`) mendapatkan `200 OK` pada endpoint kasus dan peta, inspeksi visual langsung tata letak UI, peta Leaflet, dan tab grafik pada `https://pimes.online/case-analysis` setelah *hard refresh* (`Ctrl+Shift+R` / `Cmd+Shift+R`) tetap memerlukan konfirmasi operator.
2. **Audit Lanjutan Unit CGE/Live-Daily yang Gagal & Pembersihan Definisi Ganda `app.py`:** Investigasi log kegagalan `pimes-cge-*.service` / `pimes-live-daily.service` serta refaktor pembersihan rute ganda pada `app.py` tidak dilakukan pada siklus ini guna menjaga kestabilan layanan web yang sedang beroperasi.
