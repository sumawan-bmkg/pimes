# Laporan Lengkap Progres Disertasi — PIMES V9.5-R (Edisi Terkonsolidasi 2026-12-01)

**Sistem:** Precursor Intelligence & Monitoring Evaluation System (**PIMES V9.5-R**)  
**Host Produksi:** `bmkg@10.20.229.43` (`bmkg@precursor`, `/opt/pimes`, basis data PostgreSQL `pocc`)  
**Antarmuka Web Publik:** `https://pimes.online/case-analysis`  
**Waktu Pengambilan Eviden Aktual:** `2026-12-01 10:53:20+07:00` (WIB)  

---

## Bab 1. Ringkasan Eksekutif & Kontribusi Disertasi

`[FAKTA TERVERIFIKASI]`  
Laporan ini mendokumentasikan audit teknis menyeluruh, investigasi akar masalah operasional (*end-to-end*), pemulihan layanan `pimes-web.service`, penyelarasan *view* kuorum, serta integrasi modul analisis *spatiotemporal* non-intrusif pada **PIMES V9.5-R**. Pencapaian utama yang telah dieksekusi dan diverifikasi meliputi:

1. **Penegakan Kedaulatan Gate M0 (`quorum >= 4`) & Guardrail Notifikasi:** View `public.v_formal_warning_candidates` dikeraskan menggunakan `GREATEST(4, ...)` sehingga ambang kuorum minimum tidak dapat diturunkan menjadi `2`, dan `/opt/pimes/laws/runtime/notification_dispatcher.py` baris ke-48 dipertahankan sebagai `parse_mode: "HTML"`.
2. **Pemulihan Koneksi Basis Data & Stabilitas Rute Case Analysis:** Pembersihan fallback password *hard-coded* di `app.py` menuju `.pgpass` (`0600`), perbaikan kueri SQL `column "title" does not exist` dan `bmkg.event_id`, serta integrasi sumber `public.case_analysis` (`94` baris pada `32` `analysis_date` unik, yang merepresentasikan `76` `event_date` asal kejadian unik pada `2026-01-08` s.d. `2026-12-01`) pada `/api/v2/case-analysis/cases`.
3. **Isolasi Mode Read-Only (`Zero-Mutation` GET) & Perbaikan Frontend:** Pemisahan penulisan `case_analysis*` ke `_persist_case_analysis_snapshot()` (`POST`-only) serta perbaikan `ReferenceError: stations is not defined` pada `loadCaseAnalysis()` di `case_analysis.html` dan normalisasi label kasus historis (`search`, `ANM-HIST_20260901_0901001`).
4. **Pengembangan Modul Enrichment Spatiotemporal (`spatiotemporal_coherence.py`):** Evaluasi koherensi *sliding-window* pendek (`1–3 detik`) antar-stasiun, ekstraksi fitur pendukung **PyTorch Conv1d (CNN)** dan **Spatial Graph Attention (GNN)**, serta klasifier *precursor vs. instrument/environmental/diurnal noise*.

---

## Bab 2. Arsitektur Deteksi, Mode Read-Only & Guardrail Sistem

`[FAKTA TERVERIFIKASI]`  
Arsitektur operasional PIMES V9.5-R memisahkan secara tegas otoritas keputusan produksi (**M0 Sovereign Authority**) dari lapisan pengayaan analitik (*supporting enrichment*).

![Arsitektur Deteksi dan Guardrail PIMES V9.5-R](./gambar/arsitektur_deteksi_guardrail_v95r.png)
*(Diagram ilustratif arsitektur sistem aktual yang diverifikasi per `2026-12-01 10:53:20+07:00`, sumber SVG vektor tersedia pada [gambar/arsitektur_deteksi_guardrail_v95r.svg](./gambar/arsitektur_deteksi_guardrail_v95r.svg).)*

### 2.1 Parameter & Guardrail Tetap
- **Otoritas Formal Warning M0:** `P_peak >= 0.75 AND Quorum >= 4` (`M0_QUORUM_THRESHOLD = 4` pada `/opt/pimes/web/case_analysis_engine.py` baris 18 dan `/opt/pimes/web/spatiotemporal_coherence.py` baris 25).
- **View Kandidat Formal (`public.v_formal_warning_candidates`):** Diperbarui dengan `CREATE OR REPLACE VIEW` untuk menghapus cabang `M0_ALLOW_QUORUM_2`, menjadi:
  `GREATEST(4, COALESCE(NULLIF(current_setting('M0_QUORUM_THRESHOLD'::text, true), ''::text), '4'::text)::integer) AS m0_quorum_threshold`.
- **Dispatcher Telegram:** Baris ke-48 `/opt/pimes/laws/runtime/notification_dispatcher.py` tetap:
  `payload = {"chat_id": channel_id, "text": tg_text, "parse_mode": "HTML"}` (lihat [eviden/python_compile.txt](./eviden/python_compile.txt)).
- **Status Layanan & Kompilasi:** `pimes-web.service` aktif pada `MainPID=1207374` (`ActiveState=active`, `UnitFileState=enabled`, [eviden/service_status.txt](./eviden/service_status.txt)); `/usr/bin/python3 -m py_compile` pada `app.py`, `case_analysis_routes.py`, `spatiotemporal_coherence.py`, dan `notification_dispatcher.py` menghasilkan `PY_COMPILE_EXIT=0`.

---

## Bab 3. Kronologi Investigasi & Perbaikan Akar Masalah

`[FAKTA TERVERIFIKASI]`  
Tabel berikut merangkum seluruh akar masalah yang ditemukan dan diperbaiki pada rantai *backend* hingga *frontend* `https://pimes.online/case-analysis`:

| Tahap | Gejala / Anomali | Akar Masalah Aktual | Perbaikan Terverifikasi | Bukti |
| --- | --- | --- | --- | --- |
| 1 | `GET /api/v2/case-analysis/dates` mengembalikan `count: 0` | Fallback password *hard-coded* di `app.py` tidak cocok dengan kredensial PostgreSQL user `bmkg` (`FATAL: password authentication failed`) | Dihapus dari `DB_CONFIG`; autentikasi mengandalkan `$HOME/.pgpass` (`0600`) | `ERR_PW_AUTH_CNT=0` ([eviden/audit_service.txt](./eviden/audit_service.txt)) |
| 2 | `api_cases_by_date()` gagal memuat daftar kasus & memicu log error | Kueri `anomaly_registry` merujuk kolom `title` yang tidak ada (`column "title" does not exist`) dan belum menyertakan `public.case_analysis` | Diganti ke `'Anomaly ' \|\| anomaly_id AS title` + *query* gabungan `case_analysis` (`LEFT JOIN warnings, events`) | `ERR_TITLE_CNT=0`; `2026-11-30` memuat `53` kasus |
| 3 | Pemanggilan `GET /api/v2/case-analysis/{case_id}` menambah baris baru (mis. `CASE-20261201-ANMKRAKA`) | `api_case_detail()` menjalankan `INSERT INTO case_analysis` saat menerima `GET` | Dipisahkan ke `_persist_case_analysis_snapshot()` yang hanya dipanggil via `POST .../persist` dan `POST .../generate-pdf` | `CASE_ANALYSIS_ROWS_BEFORE_GET=94` → `AFTER=94` ([eviden/case_analysis_e2e_verification.log](./eviden/case_analysis_e2e_verification.log)) |
| 4 | Kueri Ground Truth mencatat galat & event tautan `ANM-bd794a2e9a` tidak lengkap | `warning_ground_truth_matches` memakai `wgt.matched_at` dan `bmkg.event_id`/`origin_time` (kolom aktual: `wgt.warning_time_utc`, `bmkg.bmkg_event_id`, `bmkg.event_time_utc`); `source_record_id` bernilai `WRN-*` | Diperbaiki ke kolom aktual `bmkg_earthquakes` dan prioritas `warnings.event_id` (`EVT-b449a8647b`) | `ERR_DB_CNT=0`; `gt_matched=True` & `events_linked=True` |
| 5 | Startup memicu warning `No module named 'core.reporting'` & `web.oaf_routes` | Urutan `sys.path` di `app.py` menempatkan `/opt/pimes/laws` sebelum `/opt/pimes` sehingga `laws/core` membayangi `/opt/pimes/core` | Urutan `sys.path` dibalik (`/opt/pimes` di indeks `0`) dan impor opsional dijaga `importlib.util.find_spec` + log `INFO` | Log PID `1207374` bebas warning impor |
| 6 | Panel analisis tidak muncul di `https://pimes.online/case-analysis` meski `/dates` & `/cases` HTTP `200` | `loadCaseAnalysis()` di `case_analysis.html` kehilangan `const stations = getSelectedStations().join(',');` sehingga melempar `ReferenceError` sebelum `fetch()` | Variabel `stations` dipulihkan dalam `try/catch`, seluruh renderer dibuat *null-safe*, label `'search'`/`ANM-HIST_*` dinormalkan | `NODE_JS_SYNTAX_CHECK=OK`, `MISSING_DOM_IDS=0`, browser `202.90.198.63` memuat detail & map `200 OK` |

---

## Bab 4. Metodologi & Hasil Deteksi Spatiotemporal (`spatiotemporal_coherence.py`)

`[FAKTA TERVERIFIKASI]`  
Untuk meningkatkan ketahanan terhadap derau sensor tunggal serta memberikan konteks fisik pada dashboard tanpa mengganggu model *frozen* `laws-v9.5-champion.onnx` maupun gate **M0**, dikembangkan modul `/opt/pimes/web/spatiotemporal_coherence.py` (`AUTHORITY = SUPPORTING_ENRICHMENT_ONLY`):

1. **Evaluasi Koherensi Multi-Stasiun (*Sliding Window* `1–3 detik`):**  
   Normalisasi *z-score* jendela geser (`1.0 s`, `2.0 s`, `3.0 s`) per stasiun dan korelasi Pearson berbobot jarak $w_{ij} = \exp(-d_{ij}/350\text{ km})$. Pada *self-test* sintetis 4 stasiun (`LPS, SKB, CLP, TRT`), paket gelombang ULF koheren menghasilkan rata-rata koherensi **`0.9995`**, sedangkan lonjakan derau 1 sensor menghasilkan **`0.1171`** ([eviden/case_analysis_e2e_verification.log](./eviden/case_analysis_e2e_verification.log)). Bila deret waktu 1 Hz mentah tidak tersedia di DB untuk suatu kasus historis, sistem melaporkan `WAVEFORM_NOT_PROVIDED_IN_DB` (`BELUM TERSEDIA DI DB`) dan mengevaluasi konsistensi skor stasiun atau `oaf_evidence.spatial_coherence`.
2. **Skor Pendukung CNN (`Conv1d`) & Spatial GNN:**  
   Adapter PyTorch `_SpatiotemporalWaveCNN1D` (konvolusi 1D multi-skala) dan `_StationGraphAttention` (agregasi pesan antar-stasiun pada graf berbobot jarak) menghasilkan `cnn_wave_phase_score`, `gnn_spatiotemporal_score`, dan `combined_confidence`.
3. **Klasifier Prekursor vs. Gangguan Instrumen / Lingkungan / Diurnal:**  
   Mengevaluasi `quorum >= 4`, fraksi dominansi satu stasiun, koherensi antar-stasiun, indeks badai magnetik (`Kp`/`Dst` dari `geomagnetic_space_weather_daily`), serta jendela diurnal Sq (`10:00–14:00` WIB).

### 4.1 Metrik Sampel Kasus Aktual
Sumber data: [tabel/spatiotemporal_case_samples.csv](./tabel/spatiotemporal_case_samples.csv).

| `case_id` | Tanggal | `quorum` | `p_peak` | Koherensi (Sumber) | `cnn_score` | `gnn_score` | `combined_conf` | Klasifikasi |
| --- | --- | ---: | ---: | --- | ---: | ---: | ---: | --- |
| `CASE-20260901-ANMBD794` | `2026-09-01` | 4 | 0.7500 | `0.88` (`DB_OAF_SPATIAL_COHERENCE`) | 0.3556 | 0.1432 | 0.4596 | `PRECURSOR_MULTI_STATION_COHERENT` |
| `CASE-WRN-bd794a2e9a` | `2026-09-01` | 4 | 0.7500 | `0.88` (`DB_OAF_SPATIAL_COHERENCE`) | 0.4835 | 0.1999 | 0.5211 | `PRECURSOR_MULTI_STATION_COHERENT` |
| `CASE-20260905-KRAKATAU` | `2026-09-05` | 13 | 0.2537 | `0.88` (`DB_OAF_SPATIAL_COHERENCE`) | 0.2040 | 0.2201 | 0.4347 | `PRECURSOR_MULTI_STATION_COHERENT` |
| `CASE-WRN-RETRO-20261017` | `2026-10-17` | 4 | 0.7725 | `1.00` (`COMPUTED_STATION_SCORE_CONSISTENCY`) | 0.4610 | 0.1875 | 0.5495 | `PRECURSOR_MULTI_STATION_COHERENT` |
| `CASE-WRN-EQ-2026-00491` | `2026-11-30` | 4 | 0.6499 | *(Belum tersedia di DB)* | *(null)* | 0.0000 | 0.0000 | `PRECURSOR_MULTI_STATION_COHERENT` |
| `CASE-WRN-EQ-2026-00955` | `2026-11-30` | 4 | 0.6495 | *(Belum tersedia di DB)* | *(null)* | 0.0000 | 0.0000 | `PRECURSOR_MULTI_STATION_COHERENT` |

![Perbandingan Koherensi Multi-Stasiun dan Skor CNN/GNN](./gambar/perbandingan_koherensi_cnn_gnn.png)

---

## Bab 5. Audit Integritas Basis Data `pocc` & Distribusi Kasus

`[FAKTA TERVERIFIKASI]`  
Hasil audit *read-only* pada `2026-12-01 10:53:20+07:00` ([eviden/audit_db.txt](./eviden/audit_db.txt)):

- **`public.case_analysis` (Perbandingan `analysis_date` vs. `event_date` Aktual):** Total **94 baris**, **0 `analysis_date IS NULL`**, **81 baris** bertaut `warning_id`, **13 baris** eksisting/historis tanpa `warning_id`. Bila dikelompokkan berdasarkan tanggal analisis/sinkronisasi (`ca.analysis_date`), terdapat **32 tanggal unik** (`2026-09-01` s.d. `2026-12-01`; [tabel/case_analysis_date_distribution.csv](./tabel/case_analysis_date_distribution.csv)). Namun karena `public.events` tidak memiliki kolom `event_time_utc` melainkan menyimpan waktu asal kejadian pada `created_at` dan waktu sinkronisasi/pembaruan pada `updated_at`, pengelompokan berdasarkan tanggal kejadian aktual `event_date = COALESCE((e.created_at AT TIME ZONE 'Asia/Jakarta')::date, (w.issued_at AT TIME ZONE 'Asia/Jakarta')::date, ca.analysis_date)` (WIB) menyebar ke **76 tanggal unik (`2026-01-08` s.d. `2026-12-01`)** ([tabel/case_analysis_event_date_distribution.csv](./tabel/case_analysis_event_date_distribution.csv), [tabel/case_analysis_event_date_mapping.csv](./tabel/case_analysis_event_date_mapping.csv), [eviden/event_date_summary.txt](./eviden/event_date_summary.txt)).
  - **Validasi 53 Entri Backfill `HISTORICAL`:** Seluruh **53 baris** berstatus `HISTORICAL` memiliki `ca.analysis_date = 2026-11-30` dan `events.updated_at = 2026-11-30` (tanggal sinkronisasi/*backfill*), sedangkan `events.created_at` (WIB) berada pada **`2026-01-08` s.d. `2026-09-14`** dan cocok **53/53 (100%)** terhadap tanggal kejadian `bmkg_earthquakes.event_time_utc` (WIB).
  - **Tanggal Multi-Baris & Catatan Pemetaan:** Puncak distribusi menurut `event_date` (WIB) terjadi pada `2026-09-01` (**6 baris**), `2026-09-05` (**4 baris**), dan `2026-11-29` (**3 baris** warning non-*backfill*: `CASE-ANM-bd794a2e9a`, `CASE-ANM-HIST_20260901_0901001`, dan `CASE-ANM-RETRO-20261017` yang memiliki `events.created_at = 2026-11-29` serta rincian tanggal referensi `bmkg_earthquakes` tercatat pada [tabel/case_analysis_event_date_mapping.csv](./tabel/case_analysis_event_date_mapping.csv)).
- **`public.warnings`:** Total **81 baris** (`3 M0/NEW`, `77 WARNING/HISTORICAL`, `1 WARNING/UPDATED`; rentang probabilitas `0.6214` – `0.7913`), **`WRN_HIST_20260901_0901001 = 0`** ([tabel/warnings_summary_by_level_state.csv](./tabel/warnings_summary_by_level_state.csv)).
- **`public.events`:** Total **2.488 baris** (`2.278 CLOSED`, `53 HISTORICAL`, `157 NEW`), dengan **`0` orphan FK `event_id`** pada `public.case_analysis` maupun `public.warnings` ([tabel/events_summary_by_state.csv](./tabel/events_summary_by_state.csv)).
- **`public.anomaly_registry` & `anomaly_station_evidence`:** Masing-masing **12.506 baris** dan **166.732 baris**.

![Distribusi Baris public.case_analysis per Tanggal Kejadian Aktual (event_date)](./gambar/distribusi_case_analysis_per_tanggal.png)

---

## Bab 6. Kandidat M0 & Trade-off Sweep Ambang `p_peak` (`quorum >= 4`)

`[FAKTA TERVERIFIKASI]`  
Kueri pada `public.v_formal_warning_candidates` (`p_peak >= 0.75 AND quorum >= 4`, sumber: [tabel/candidates.csv](./tabel/candidates.csv) & [eviden/sweep.txt](./eviden/sweep.txt)):

- **3 Kandidat M0:** `ANM-RETRO-20261017` (`p_peak=0.7725`, `quorum=4`, `evidence_score=0.8964`), `ANM-HIST_20260901_0901001` (`0.75`, `4`, `0.8001`), dan `ANM-bd794a2e9a` (`0.7500`, `4`, `0.8240`).
- **Sweep Ambang (`quorum >= 4`):** Ambang `0.75`, `0.72`, `0.70` mempertahankan **3** kandidat (`2 CANONICAL_BMKG_GT`, `1 MATCHED_CONFIRMED`, `0 UNMATCHED`), sedangkan penurunan ke `0.65` dan `0.60` meningkatkan kandidat menjadi **85** (`17 UNMATCHED`) dan **537** (`88 UNMATCHED`).

![Perbandingan 3 Kandidat M0](./gambar/m0_candidates_comparison.png)
![Trade-off Sweep Ambang p_peak](./gambar/sweep_p_peak_quorum4.png)

---

## Bab 7. Temuan, Anomali & Batas Verifikasi Manual

### 7.1 Temuan dan Anomali
`[TEMUAN/ANOMALI]`
1. **Pergeseran Data Operasional Berkelanjutan:** Jumlah baris `public.events` meningkat dari baseline `1.667` → `2.262` (30 Nov) → `2.488` (1 Des) oleh kolektor runtime aktif, dan `public.case_analysis` mencapai `94` baris akibat penulisan historis sebelum pembatasan `GET` *zero-mutation* diterapkan.
2. **Ketidakhadiran Waveform 1 Hz & Evidence Stasiun pada 53 Kasus Backfill `2026-11-30`:** Baris `WRN-EQ-2026-*` belum memiliki entri di `anomaly_station_evidence` (`station_evidence_rows = 0`), sehingga dashboard menampilkan `BELUM TERSEDIA DI DB` secara transparan untuk `cnn_wave_phase_score` dan koherensi.
3. **Daftar Stasiun Kosong pada `ANM-RETRO-20261017`:** Kolom `stations` pada `v_formal_warning_candidates` masih kosong (`""`) meski `quorum = 4`.

### 7.2 Item Belum Terverifikasi / Perlu Tindakan Manual
`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`
1. **Verifikasi Visual Interaktif Peramban Eksternal:** Meskipun log server PID `1207374` mengonfirmasi peramban eksternal (`202.90.198.63`) telah memanggil endpoint detail kasus dan peta (`200 OK`) pada `10:44:01`–`10:44:06`, pemeriksaan visual langsung atas tata letak DOM, peta Leaflet, dan grafik tab pada `https://pimes.online/case-analysis` setelah *hard refresh* (`Ctrl+Shift+R` / `Cmd+Shift+R`) tetap perlu dikonfirmasi langsung pada peramban operator.
2. **Audit Lanjutan `ANM-RETRO-20261017` & Waveform 1 Hz:** Penelusuran metadata stasiun `ANM-RETRO-20261017` serta integrasi penyimpanan cuplikan gelombang 1–3 detik ke DB untuk evaluasi `WAVEFORM_SLIDING_WINDOW` secara penuh.

---

## Bab 8. Narasi Ilmiah Menyeluruh Sistem PIMES V9.5-R (Bagian A)

`[FAKTA TERVERIFIKASI]`  
Naskah lengkap berbentuk monograf bab disertasi tersimpan di folder khusus [narasi_disertasi/01_sistem_pimes_arsitektur_basis_data_dan_tata_kelola.md](./narasi_disertasi/01_sistem_pimes_arsitektur_basis_data_dan_tata_kelola.md). Secara terintegrasi, sistem **PIMES V9.5-R** beroperasi berdasarkan tiga pilar tata kelola rekayasa berikut:

1. **Pemisahan Domain Otoritas:**
   - **Inti Ilmiah Beku (*Frozen Scientific Core*):** Penyandi **LAWS** (`v8_supcon_merged.onnx` / `laws-v9.5-champion`) dan modul kalibrasi **ST-LAF** terikat pada verifikasi integritas SHA-256 (`EXPECTED_LAWS_HASH`, `EXPECTED_STLAF_HASH`, `EXPECTED_REGISTRY_HASH`, `EXPECTED_PRIORS_HASH` pada `/opt/pimes/web/case_analysis_engine.py`).
   - **Otoritas Keputusan Tunggal (`M0_REMAINS_SOLE_AUTHORITY`):** Hanya kombinasi $P_{\text{peak}} \ge 0{,}75$ dan $\text{quorum} \ge 4$ (`M0_QUORUM_THRESHOLD = 4`) yang berhak mempromosikan kandidat ke status *Formal Warning*. Subsistem **OAF** beroperasi sebagai `SHADOW_ONLY (ZERO WARNING AUTHORITY)`, sementara `spatiotemporal_coherence.py` berstatus `SUPPORTING_ENRICHMENT_ONLY`.
   - **Lapisan Forensik Web *Zero-Mutation*:** Seluruh endpoint `GET /api/v2/case-analysis/*` dilarang melakukan penulisan ke DB; persistensi snapshot (`_persist_case_analysis_snapshot()`) dan pembangkitan PDF hanya dipicu melalui metode `POST`.
2. **Orkestrasi Layanan `systemd` & Topologi 24 Stasiun BMKG:**
   - Produksi dijalankan oleh **5 daemon aktif** (`pimes-web.service` port `8080`, `pimes-api.service` port `8000`, `pimes-runtime.service`, `pimes-telegram-worker.service` polling per `10s`, `pimes-dashboard.service` port `8501`, plus `pimes-phase4-shadow.service` dengan `PUBLIC_WARNING=HARD_DISABLED`) dan **13 timer `systemd`**, termasuk `pimes-intelligence.timer` tiap `10 menit` (`laws_stlaf_production_runner.py`), `pimes-ground-truth.timer` tiap `30 menit`, serta `pimes-inference.timer` tiap `1 jam` (`/opt/pimes/apps/run_all_stations.py`).
   - Jaringan magnetometer tri-aksial (`H`, `D`, `Z` pada `1 Hz`) mencakup **`CANONICAL_24_STATIONS`**, terdiri atas **`13` stasiun `DATA_READY`** (`ALR, AMB, CLP, GTO, LPS, LUT, LWK, MLB, PLU, SKB, TNT, TRT, YOG`) dan **`11` stasiun `DATA_UNAVAILABLE`** (`GSI, JYP, KPY, LWA, SBG, SCN, SMI, SRG, SRO, TND, TRD`), dengan `SRG` dan `KPY` bertindak sebagai `FORENSIC_CONTROL_STATIONS`.
3. **Ekosistem Basis Data `pocc` (38 Tabel + 16 *View*) & Notifikasi Ganda:**
   - Alur relasional mengalir dari `predictions` (~`165.018` est.) & `decisions` (~`161.150` est.) $\rightarrow$ `fused_events` (~`14.941` est.) $\rightarrow$ `anomaly_registry` (**`12.506`**), `anomaly_station_evidence` (**`166.732`**), `watch_evidence_analysis` (**`12.506`**), dan `oaf_evidence` (~`1.501` est.) $\rightarrow$ `events` (**`2.488`**), `warnings` (**`81`**), dan `case_analysis` (**`94`**), tervalidasi oleh `bmkg_earthquakes` & `warning_ground_truth_matches`.
   - Pengiriman peringatan Telegram memakai **baris ke-48 `notification_dispatcher.py` (`parse_mode: "HTML"`)** dan pekerja antrean transaksional `pimes_telegram_notification_state` (`SELECT ... FOR UPDATE SKIP LOCKED`, maksimal 5 percobaan ulang), sementara email ilmiah hanya diterbitkan untuk peringatan formal non-historis.

`[TEMUAN/ANOMALI]`
- Audit `systemd` pada `2026-12-01 13:22 WIB` mencatat empat unit *batch* dalam keadaan `failed` (`pimes-cge-evidence.service`, `pimes-cge-hourly.service`, `pimes-live-daily.service`, `pimes-monthly-evidence.service`), definisi ulang fungsi bernama sama di `app.py` (seperti `api_health`, `api_event_detail`, dan blok `api_pvv_*`/`api_warnings_*`), *404* pada `/badai-magnet`, serta konstanta statis `(2.7, -12.0)` pada `get_latest_cosmic_indices()` di `laws_stlaf_production_runner.py`.

---

## Bab 9. Perjalanan End-to-End Raw Data Hingga Analisis Prekursor (Bagian B)

`[FAKTA TERVERIFIKASI]`  
Uraian matematis dan operasional terperinci tersedia pada [narasi_disertasi/02_alur_end_to_end_raw_data_hingga_analisis_prekursor.md](./narasi_disertasi/02_alur_end_to_end_raw_data_hingga_analisis_prekursor.md). Ringkasan rangkaian pemrosesan enam tahap tersebut adalah sebagai berikut:

1. **Tahap 1 — Akuisisi & Validasi Data Mentah (`1 Hz`):** Kolektor SFTP (`sftp_collector.py`, `bmkg_sync.py`) menarik berkas harian `S*.???` ke `/opt/pimes/data/raw/<STN>/`. Parser `SCNParser` membaca tiga komponen medan magnet (`H`, `D`, `Z` pada `1.0 Hz`; `86.400` sampel/hari), menolak berkas kosong dan berkas berumur $> 48\text{ jam}$ (`MAX_FILE_AGE_HOURS = 48.0`), serta membedakan cap waktu asal kejadian (`events.created_at` & `bmkg_earthquakes.event_time_utc`) dari tanggal sinkronisasi/*backfill* (`events.updated_at`, `warnings.issued_at`, `case_analysis.analysis_date`).
2. **Tahap 2 — Pra-Pemrosesan, Bandpass Pc3, Pooling, CWT & *Sliding Window* `1–3 s`:**
   - `GeomagneticSignalProcessor.handle_gaps()` menerapkan *Cubic Spline* untuk celah $\le 5\text{ detik}$ dan *zero-padding* + *binary mask* untuk celah $> 5\text{ detik}$, dilanjutkan filter **Butterworth orde-4 nol-fase** (`signal.butter` + `signal.filtfilt`) pada pita **ULF Pc3 (`0.022–0.1 Hz`, periode `10–45 detik`)** dan kalkulasi rasio $Z/H$.
   - `V2TensorGenerator` melakukan *60-second mean pooling* (`86.400` $\rightarrow$ `1.440` langkah/hari) dan *Continuous Wavelet Transform* dengan wavelet **Complex Morlet `'cmor1.5-1.0'`** pada **128 skala logaritmik** (`0.0005–0.1 Hz`) untuk membentuk tensor `float32` berdimensi **`(3, 128, 1440)`**.
   - Untuk deteksi koherensi gelombang cepat lintas stasiun, `evaluate_sliding_window_coherence()` menerapkan normalisasi *z-score* kausal berjendela geser **`(1.0, 2.0, 3.0)` detik** dan korelasi berbobot jarak $w_{ij} = \exp(-d_{ij}/350\text{ km})$, dengan `run_self_test()` membuktikan `0.9995` untuk paket gelombang koheren vs `0.1171` untuk lonjakan *spike* satu sensor. Ketidaktersediaan deret waktu `1 Hz` pada kasus historis dilaporkan eksplisit sebagai `WAVEFORM_NOT_PROVIDED_IN_DB`.
3. **Tahap 3 — Penyandian `LAWS` `128D` & Kalibrasi `ST-LAF`:** `SharedEncoder` (`EfficientNet-B1 → GRU → GNN → Cosmic Gate → projection_head`) pada runtime **ONNX** (`v8_supcon_merged.onnx`) mengubah tensor `(1, 3, 128, 1440)` dan `[Kp_norm, Dst_norm]` menjadi vektor unit `128D`. `StationActivityIndex` menggabungkan deviasi sudut $\theta = \arccos(\hat{v} \cdot \hat{c}_{\text{net}})$ terhadap sentroid baseline (bobot `0.60`) dengan koherensi & amplitudo fungsi transfer **Hattori ULF (`0.01–0.05 Hz`)** (bobot `0.40`), menghasilkan probabilitas terkalibrasi $p \in [0{,}05, 0{,}99]$ dan *activity index* `0–100` ke tabel `predictions`.
4. **Tahap 4 — Pemodelan Spatiotemporal Pendukung (CNN / GNN) & Penolakan Derau:** Modul `spatiotemporal_coherence.py` menjalankan bank konvolusi 1D deterministik PyTorch (`_SpatiotemporalWaveCNN1D`, *kernel* `2` dan `3`) atas trajektori/profil stasiun (`cnn_wave_phase_score`) serta *graph attention* jarak stasiun (`_StationGraphAttention`, simpul 4-fitur dan matriks $A_{ij} \propto \exp(-d_{ij}/350\text{ km})$) untuk `gnn_spatiotemporal_score`. Klasifier kebisingan memisahkan `PRECURSOR_MULTI_STATION_COHERENT` dari `LOCAL_OR_INSTRUMENT_NOISE_SUSPECT` (`quorum < 4` atau `dominant_fraction > 0.70`), `SPACE_WEATHER_DISTURBANCE_OVERLAP` (`Kp >= 5.0` atau `Dst <= -50 nT`), dan `DIURNAL_OR_SUBTHRESHOLD_VARIATION` (`10:00–14:00 WIB` sub-ambang).
5. **Tahap 5 — Fusi Klaster, Gate Kuorum `M0` & Persistensi Terkonsolidasi:** Stasiun aktif (`probability >= 0.20`, $\ge 2$ stasiun unik) membentuk `fused_events` dan melewati gerbang tunggal **M0** (`p_peak >= 0.75 AND quorum >= 4`, dikeraskan oleh `GREATEST(4, ...)` pada `v_formal_warning_candidates`). Seluruh rekaman terhubung ke `events` (`2.488`), `warnings` (`81`), dan `case_analysis` (`94` baris pada `76` tanggal `event_date` WIB unik), dengan **53 entri *backfill* `HISTORICAL`** tervalidasi `53/53` terhadap tanggal `bmkg_earthquakes`.
6. **Tahap 6 — Notifikasi & Eksplorasi Web `https://pimes.online/case-analysis`:** Peringatan dikirim via Telegram HTML (`parse_mode: "HTML"`) melalui *outbox* transaksional, sementara operator menelaah kasus secara *zero-mutation* melalui endpoint `GET` (ringkasan, stasiun, linimasa 13 tahap, koherensi CNN/GNN, peta GeoJSON Leaflet, dan *ground truth*) serta menyegel snapshot atau PDF melalui `POST`.

---

## Bab 10. Indeks Paket Eviden & Naskah Khusus Disertasi

`[FAKTA TERVERIFIKASI]`  
Seluruh naskah monograf khusus tersimpan di [narasi_disertasi/00_ringkasan_dan_panduan_naskah.md](./narasi_disertasi/00_ringkasan_dan_panduan_naskah.md), [narasi_disertasi/01_sistem_pimes_arsitektur_basis_data_dan_tata_kelola.md](./narasi_disertasi/01_sistem_pimes_arsitektur_basis_data_dan_tata_kelola.md), dan [narasi_disertasi/02_alur_end_to_end_raw_data_hingga_analisis_prekursor.md](./narasi_disertasi/02_alur_end_to_end_raw_data_hingga_analisis_prekursor.md). Seluruh daftar file, ukuran byte, hash SHA-256 aktual, dan status verifikasi terdokumentasi lengkap pada [MANIFES_EVIDEN_DISERTASI.md](./MANIFES_EVIDEN_DISERTASI.md) dan [tabel/manifes_artefak_disertasi.csv](./tabel/manifes_artefak_disertasi.csv).
