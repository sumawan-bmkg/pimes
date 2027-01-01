# Bagian B — Perjalanan End-to-End dari Raw Data Geomagnetik Hingga Analisis Prekursor pada PIMES V9.5-R

**Rujukan Utama:** [laporan_lengkap_disertasi.md](../laporan_lengkap_disertasi.md) | [Bagian A — Arsitektur & Tata Kelola](./01_sistem_pimes_arsitektur_basis_data_dan_tata_kelola.md)  
**Basis Kode Terverifikasi:** `/opt/pimes` pada `bmkg@10.20.229.43` (`pocc` database)

---

## Ringkasan Alur Pemrosesan 6 Tahap `[FAKTA TERVERIFIKASI]`

Perjalanan data di dalam PIMES V9.5-R mengubah rekaman medan magnet bumi mentah berfrekuensi `1 Hz` menjadi evaluasi probabilistik multi-stasiun, klasifikasi kebisingan fisik, kandidat peringatan formal **M0**, hingga penyajian forensik di `https://pimes.online/case-analysis` melalui enam tahap berurutan:

$$\text{Raw SCN (1 Hz)} \xrightarrow{\text{1. Ingest \& QC}} \text{H, D, Z Bersih} \xrightarrow{\text{2. Filter Pc3, Pooling \& CWT}} \text{Tensor }(3,128,1440) \xrightarrow{\text{3. LAWS 128D + ST-LAF}} \text{Skor Stasiun}$$
$$\xrightarrow{\text{4. Enrich CNN/GNN + SW 1--3s}} \text{Klasifikasi Fisik} \xrightarrow{\text{5. Fusi + Gate }M0\,(q\ge 4)} \text{Events / Warnings / Cases} \xrightarrow{\text{6. Dispatch \& Web RO}} \text{HTML Alert + Dashboard}$$

---

## Tahap 1 — Akuisisi Raw Data, Validasi Kesegaran & Asal Cap Waktu `[FAKTA TERVERIFIKASI]`

### 1.1 Ingest & Validasi Data Mentah (`S*.???` / SCN)
1. **Akuisisi Stasiun:** Skrip kolektor (`collector/sftp_collector.py` memakai parameter `/opt/pimes/config/bmkg_sftp.yaml`, serta `laws/runtime/bmkg_sync.py`) menghimpun berkas rekaman harian berformat SCN (`SYYMMDD.<STN>` / pola `S*.???`) menuju `/opt/pimes/data/raw/<STN>/`.
2. **Pembacaan Komponen Tri-Aksial:** `SCNParser.parse_scn_file()` (di `/opt/pimes/laws/runtime/laws_stlaf_production_runner.py`) dan `read_604rcsv_new_python()` (di `generate_runtime_tensor.py`) mengekstrak deret waktu tiga komponen ortogonal medan magnet bumi pada laju cuplik **`1.0 Hz`** (`86.400` sampel untuk `24 jam`):
   - **Komponen H:** Intensitas horizontal arah utara (*Northward*),
   - **Komponen D:** Deklinasi / arah timur (*Eastward*),
   - **Komponen Z:** Komponen vertikal (*Vertical*).
3. **Penyaringan Kesegaran & Kelayakan Berkas:**
   - Hanya direktori stasiun valid di dalam `CANONICAL_STATIONS` yang diproses (mengecualikan direktori non-stasiun `SCN`, `ARCHIVE`, `MKDIR`, `KINDEX`).
   - Berkas kosong (`st_size == 0` pada `laws_stlaf_production_runner.py`; `< 1000 byte` pada `apps/run_all_stations.py`) ditolak sejak awal.
   - Berkas yang berumur lebih dari **`MAX_FILE_AGE_HOURS = 48.0`** jam dilewati (`Skipping stale file`) dan dipantau terpisah melalui endpoint kesegaran jaringan `/api/v2/stations/freshness` (ambang usang `48 jam`).

### 1.2 Semantik & Asal Cap Waktu Lintas Tabel (`pocc`)
Penelusuran skema PostgreSQL `pocc` membuktikan bahwa interpretasi kronologis kejadian menuntut pemisahan tegas antara **waktu asal kejadian** dan **waktu pemrosesan/*backfill***:

| Tabel & Kolom | Makna Temporal Aktual | Temuan Kritis pada Data `HISTORICAL` |
| --- | --- | --- |
| `bmkg_earthquakes.event_time_utc` | Waktu asal gempa resmi BMKG (UTC, ditampilkan ke WIB `+07:00`) | Cocok **`53/53` (`100%`)** terhadap tanggal WIB `events.created_at` pada 53 entri *backfill* |
| `events.created_at` & `events.updated_at` | `public.events` **tidak memiliki** kolom `event_time_utc`; `created_at` merekam waktu asal kejadian, sedangkan `updated_at` merekam pembaruan/*sinkronisasi* terakhir | 53 entri `HISTORICAL` memiliki `created_at` pada `2026-01-08` s.d. `2026-09-14` WIB dan `updated_at = 2026-11-30` |
| `warnings.issued_at` | Waktu penerbitan rekaman ke `public.warnings` | Untuk 53 entri *backfill* (`WRN-EQ-*`/`WRN-BMKG-*`), `issued_at` bertepatan dengan hari sinkronisasi `2026-11-30` |
| `case_analysis.analysis_date` | Tanggal bucket analisis/tautan operasional di tabel `case_analysis` | Berupa **32 tanggal unik** (`2026-09-01` s.d. `2026-12-01`) karena 53 entri *backfill* terkumpul pada `analysis_date = 2026-11-30` |
| `event_date` (WIB) Terderivasi | `COALESCE((e.created_at AT TIME ZONE 'Asia/Jakarta')::date, (w.issued_at AT TIME ZONE 'Asia/Jakarta')::date, ca.analysis_date)` | Menyebar **94 baris** `case_analysis` menjadi **76 tanggal kejadian unik (`2026-01-08` s.d. `2026-12-01`)** |

---

## Tahap 2 — Pra-Pemrosesan Sinyal, Penanganan Celah, Transformasi Wavelet & Normalisasi *Sliding Window* 1–3 Detik `[FAKTA TERVERIFIKASI]`

### 2.1 *Hybrid Gap Strategy* & Penapisan Bandpass ULF Pc3 (`GeomagneticSignalProcessor`)
Pada `/opt/pimes/laws/preprocessing_bundle/core/signal_processing.py`, sinyal mentah `1.0 Hz` melalui dua tahap pemurnian:
1. **Penanganan Celah (*Missing Data / NaN*):** `handle_gaps()` mendeteksi segmen `NaN` terhubung melalui pelabelan morfologis (`scipy.ndimage.label`):
   - **Celah pendek ($\le 5$ detik):** Diinterpolasi menggunakan *Cubic Spline* (`scipy.interpolate.CubicSpline`) dengan konteks hingga `10` sampel tetangga di kiri dan `10` di kanan (jatuh ke interpolasi linear bila titik tetangga $\le 2$), menjaga kesinambungan fase untuk filter.
   - **Celah panjang ($> 5$ detik):** Diisi *zero-padding* (`0.0`) dan ditandai `0` pada `binary_mask` per kanal; masker global dibentuk lewat perkalian ketiga kanal ($M_{\text{global}} = M_H \cdot M_D \cdot M_Z$) agar artefak interpolasi panjang tidak mencemari fitur.
2. **Penapisan Bandpass Pulsasi Pc3 & Rasio Polarisasi $Z/H$:** `bandpass_filter()` menerapkan filter **Butterworth orde-4 nol-fase** (`signal.butter(..., order=4, btype='band')` + `signal.filtfilt`) pada rentang frekuensi pulsasi mikropulsasi geomagnetik **Pc3: `0.022–0.1 Hz` (`22–100 mHz`, periode `10–45 detik`)** relatif terhadap frekuensi Nyquist ($0{,}5\text{ Hz}$). Selain itu, dihitung rasio polarisasi litosferik $Z/H$ pada sinyal mentah maupun sinyal terfilter Pc3 (`calculate_zh_ratio`).

### 2.2 *Temporal Pooling* 60 Detik & Skalogram CWT (`V2TensorGenerator`)
Pada `/opt/pimes/laws/preprocessing_bundle/core/tensor_generator.py` dan `generate_runtime_tensor.py`:
1. **Reduksi Resolusi Temporal (*60s Mean Pooling*):** Sinyal terfilter Pc3 dipadatkan dengan rata-rata per jendela `pool_size = 60` detik (*edge-padded*), mereduksi `86.400` titik (`1 Hz`) menjadi **`1.440` langkah waktu** (`1 titik/menit`), sedangkan *binary mask* mengalami *min-pooling* (bila satu detik dalam satu menit tidak valid, seluruh menit bertanda `0`).
2. **Transformasi Wavelet Kontinu (*CWT*):** Menggunakan *mother wavelet* **Complex Morlet `'cmor1.5-1.0'`** (`pywt.cwt`) pada **128 skala logaritmik** (`np.geomspace(0.0005, 0.1, num=128)` dari pita Pc5 `0.5 mHz` hingga Pc3 `100 mHz`), diambil magnitudo mutlak koefisien $|W(a, b)|$.
3. **Konstruksi Tensor & Kontrol Kualitas:** Tiga skalogram (`H`, `D`, `Z`) ditumpuk menjadi tensor `float32` berdimensi **`(3, 128, 1440)`** dengan pemeriksaan `np.isnan` dan `np.isinf` (opsional dinormalisasi *z-score* per kanal pada metode `zscore_normalize`).

### 2.3 Normalisasi *Sliding Window* Pendek `1–3 Detik` (`spatiotemporal_coherence.py`)
Berbeda dengan *pooling* `60 detik` pada encoder harian, evaluasi koherensi gelombang cepat dalam modul `/opt/pimes/web/spatiotemporal_coherence.py` beroperasi pada resolusi tinggi:
- `_sliding_window_zscore(arr, win_samples)` menormalisasi sinyal kausal menggunakan rerata dan simpangan baku kumulatif bergulir (*cumulative sum*) pada jendela pendek **`windows_sec = (1.0, 2.0, 3.0)` detik**:
  $$z_i = \frac{x_i - \mu_{[i-w+1, i]}}{\max(\sigma_{[i-w+1, i]}, 10^{-6})}$$
- Korelasi silang pasangan stasiun $\rho_{ij}$ diberi bobot peluruhan spasial eksponensial $w_{ij} = \exp(-d_{ij}/350\text{ km})$ menggunakan jarak *Haversine* dalam radius tetangga `max_neighbor_km = 650.0` km, disertai rasio penekanan lonjakan lokal (`local_spike_suppression_ratio`), yaitu energi rata-rata tumpukan sinyal lintas stasiun (*cross-station stack*) dibagi energi maksimum satu stasiun.
- **Hasil Uji Pembanding (`run_self_test()`, [case_analysis_e2e_verification.log](../eviden/case_analysis_e2e_verification.log)):** Gelombang ULF koheren pada 4 stasiun (`LPS, SKB, CLP, TRT`) menghasilkan `coherent_mean = 0.9995`, sedangkan lonjakan *spike* instrumen tunggal (`15.0` pada `LPS` dengan derau acak di stasiun lain) tereduksi menjadi `noise_mean = 0.1171`.
- **Protokol Transparansi Data Historis:** Untuk kasus di mana deret waktu `1 Hz` tidak tersimpan di DB (termasuk 53 entri *backfill* `2026-11-30`), fungsi mengembalikan `available = False` dengan mode eksplisit `"WAVEFORM_NOT_PROVIDED_IN_DB"` sehingga koherensi beralih secara berjenjang ke `DB_OAF_SPATIAL_COHERENCE` (`oaf_evidence.spatial_coherence`), atau `COMPUTED_STATION_SCORE_CONSISTENCY` ($1 - \min(\text{CV}, 1)$ dari skor stasiun aktif), atau `"BELUM_TERSEDIA_DI_DB"`.

---

## Tahap 3 — Penyandian Neural Beku `LAWS` & Kalibrasi Aktivitas `ST-LAF` `[FAKTA TERVERIFIKASI]`

### 3.1 *Shared Core Encoder* (`SharedEncoder`, `laws/core/v8_supcon_encoder.py`)
Dengan paradigma *"Single Inference, Multiple Downstreams"*, model induk beku menjalankan satu kali inferensi per stasiun melalui runtime produksi **ONNX** (`v8_supcon_merged.onnx` pada `CPUExecutionProvider`; cadangan PyTorch `v8_supcon_best.pth`):
- **Arsitektur Internal:** `EfficientNet-B1` (pengekstrak fitur spasial-spektral skalogram 2D) $\rightarrow$ `GRU` (pemodelan sekuensial temporal) $\rightarrow$ `GNN` (relasi antar-representasi) $\rightarrow$ `Cosmic Gate` (kondisioning cuaca antariksa `[Kp_norm, Dst_norm]`) $\rightarrow$ `projection_head`.
- **Masukan & Keluaran:** Menerima `scalogram (1, 3, 128, 1440)` dan `cosmic (1, 2)` `float32`, menghasilkan **vektor proyeksi laten `128D` ternormalisasi $L_2$** (`proj_vec` berdimensi `(1, 128)` pada hipersfer satuan).

### 3.2 Indeks Aktivitas Stasiun & Fungsi Transfer ULF Hattori (`StationActivityIndex`)
Modul `/opt/pimes/laws/downstream/lt_laf/station_activity.py` mengonversi vektor laten `128D` menjadi skor stasiun terkalibrasi tanpa mengubah bobot inti:
1. **Deviasi Arah Sudut pada Hipersfer 128D:** Menghitung sudut kosinus $\theta = \arccos(\text{clip}(\hat{v} \cdot \hat{c}_{\text{net}}, -1, 1))$ terhadap sentroid jaringan tenang (`/opt/pimes/runtime/stlaf_baseline_centroid.npy`) yang diperbarui tiap siklus menggunakan median kokoh dan *Exponential Moving Average* ($\alpha = 0{,}05$). Nilai latar tenang berada di sekitar `0.02–0.05 rad`, sedangkan anomali meningkat pada $\ge 0{,}11\text{ rad}$, dipetakan ke `dir_score = clip((theta_rad - 0.015) / 0.145, 0, 1)`.
2. **Bukti Fisik Fungsi Transfer ULF (`SingleStationTransferFunction` / Hattori DCA):** Untuk deret H, D, Z berpanjang $\ge 256$ sampel pada pita **`0.01–0.05 Hz`**, dihitung koherensi (`ca_coherence`) dan amplitudo (`ca_amplitude`), dinormalisasi lalu digabung:
   $$\text{ulf\_score} = 0{,}60 \cdot \text{clip}\!\left(\frac{\text{ca\_coh} - 0{,}03}{0{,}37}\right) + 0{,}40 \cdot \text{clip}\!\left(\frac{\text{ca\_amp} - 0{,}15}{0{,}55}\right)$$
3. **Skor & Probabilitas Terkalibrasi:**
   $$\text{raw\_evidence} = 0{,}60 \cdot \text{dir\_score} + 0{,}40 \cdot \text{ulf\_score}, \qquad p_{\text{cal}} = \text{clip}(0{,}16 + 0{,}78 \cdot \text{raw\_evidence},\ 0{,}05,\ 0{,}99)$$
   Hasilnya dicatat ke tabel PostgreSQL `predictions` sebagai `activity_index` (`0–100`) dan `probability` (`activity_index / 100.0`).

---

## Tahap 4 — Pemodelan Spatiotemporal Pendukung (CNN / GNN / Urutan Waktu) & Penolakan Kebisingan `[FAKTA TERVERIFIKASI]`

Lapisan pengayaan non-intrusif di `/opt/pimes/web/spatiotemporal_coherence.py` (`AUTHORITY_LABEL = "SUPPORTING_ENRICHMENT_ONLY (M0_REMAINS_SOLE_AUTHORITY)"`) menyediakan pembacaan pola spatiotemporal bagi peneliti dan operator tanpa menurunkan ambang `quorum >= 4`:

1. **Pengekstrak Fase Urutan Waktu 1D-CNN (`_SpatiotemporalWaveCNN1D`):**
   - Ketika tersedia riwayat `p_peak_trajectory` (`WATCH_TEMPORAL_TRAJECTORY`) dari `watch_temporal_features` atau minimal `3` stasiun aktif terurut jarak episentral (`DISTANCE_ORDERED_STATION_PROFILE`), tensor urutan waktu `(1, 1, T)` dilewatkan ke bank konvolusi 1D deterministik PyTorch ber-kernel `2` dan `3` (`nn.Conv1d` dengan aktivasi `tanh`), menghasilkan `cnn_wave_phase_score` $\in [0, 1]$.
2. **Jaringan Atensi Graf Spasial Stasiun (`_StationGraphAttention`):**
   - Setiap stasiun aktif menjadi simpul graf berfitur 4 dimensi: $[\text{clip}(\text{anomaly\_score}),\ \text{clip}(\text{activity})/1{,}5,\ \text{clip}(\text{weight}),\ \exp(-d_i/400)]$.
   - Matriks ketetanggaan $A_{ij} = \exp(-d_{ij}/350\text{ km})$ ($A_{ii} = 1$) dinormalisasi per baris, dilakukan propagasi pesan tetangga $\text{msg} = A \cdot H$, lalu gerbang kesamaan kosinus ($\text{sim} = \max(0, \cos(h_i, \text{msg}_i))$) membobot kesepakatan antar-tetangga untuk menghasilkan `gnn_spatiotemporal_score`.
   - `combined_confidence` menggabungkan rerata `[cnn_score, gnn_score, evidence_coherence]` yang diskalakan oleh faktor kuorum $(0{,}6 + 0{,}4 \cdot \min(1, q/4))$.
3. **Klasifier Prekursor vs. Gangguan Instrumen / Lingkungan / Diurnal (`disturbance_classifier`):**
   - **`LOCAL_OR_INSTRUMENT_NOISE_SUSPECT`:** Jika `quorum < 4`, atau satu stasiun mendominasi (`dominant_fraction > 0.70`) dengan koherensi rendah (`< 0.45` atau `None`).
   - **`SPACE_WEATHER_DISTURBANCE_OVERLAP`:** Jika indeks cuaca antariksa pada `geomagnetic_space_weather_daily` menunjukkan badai geomagnetik (`Kp >= 5.0` atau `Dst <= -50.0 nT`).
   - **`DIURNAL_OR_SUBTHRESHOLD_VARIATION`:** Jika puncak anomali jatuh pada jendela variasi diurnal $S_q$ (`10:00–14:00 WIB`) dengan $P_{\text{peak}} < 0{,}35$ dan koherensi $< 0{,}65$, atau $P_{\text{peak}} < 0{,}20$.
   - **`PRECURSOR_MULTI_STATION_COHERENT`:** Jika `quorum >= 4` dan koherensi lintas stasiun mendukung respons koheren jaringan.

Evaluasi terhadap enam sampel kasus aktual ([spatiotemporal_case_samples.csv](../tabel/spatiotemporal_case_samples.csv)) menunjukkan bahwa kasus ber-bukti stasiun lengkap seperti `CASE-20260901-ANMBD794` (`cnn=0.3556`, `gnn=0.1432`, `combined=0.4596`, `coh=0.88`) dan `CASE-WRN-RETRO-20261017` (`cnn=0.4610`, `gnn=0.1875`, `combined=0.5495`, `coh=1.00`) terklasifikasi `PRECURSOR_MULTI_STATION_COHERENT`, sementara dua kasus *backfill* (`CASE-WRN-EQ-2026-00491`, `CASE-WRN-EQ-2026-00955`) secara jujur melaporkan koherensi & CNN sebagai `None` (`BELUM TERSEDIA DI DB`) karena ketiadaan baris di `anomaly_station_evidence`.

![Perbandingan Koherensi Multi-Stasiun dan Skor CNN/GNN](../gambar/perbandingan_koherensi_cnn_gnn.png)

---

## Tahap 5 — Fusi Klaster, Gate Kuorum `M0`, Persistensi & Rekonsiliasi Historis `[FAKTA TERVERIFIKASI]`

1. **Klasterisasi Spatiotemporal (`fused_events`):** Stasiun yang melewati ambang aktivitas awal (`probability >= 0.20`) dideduplikasi menurut kode fisik unik. Apabila $\ge 2$ stasiun unik aktif dalam satu siklus, `laws_stlaf_production_runner.py` membentuk rekaman `fused_events` (`EVT-...`) dengan sentroid geografis rata-rata, `fused_probability`, dan daftar `stations[]`.
2. **Evaluasi *M0 Sovereign Gate*:**
   - **Tingkat *WATCH*:** $P_{\text{peak}} \ge 0{,}20$ (`M0_WATCH_THRESHOLD`).
   - **Tingkat *FORMAL WARNING (M0)*:** Hanya terpicu jika **$P_{\text{peak}} \ge 0{,}75$ DAN $\text{quorum} \ge 4$**. Analisis *sweep* ambang pada `public.v_formal_warning_candidates` ([sweep.txt](../eviden/sweep.txt)) membuktikan bahwa pada `quorum >= 4`, rentang `0.70–0.75` menjaga **3 kandidat formal presisi tinggi** (`ANM-RETRO-20261017`, `ANM-HIST_20260901_0901001`, `ANM-bd794a2e9a` dengan `0 UNMATCHED`), sedangkan pelonggaran ke `0.65` melonjakkan kandidat ke **85** (`17 UNMATCHED`) dan `0.60` ke **537** (`88 UNMATCHED`).
3. **Konsolidasi Basis Data & Rekonsiliasi 53 Event Backfill:**
   - Seluruh **81 baris** `public.warnings` dan **13 kasus** non-warning terkonsolidasi menjadi **94 baris** pada `public.case_analysis` (**0 orphan `event_id`**; `WRN_HIST_20260901_0901001 = 0`).
   - Ketika dikelompokkan menurut `event_date` (WIB) aktual alih-alih `ca.analysis_date`, **94 kasus** tersebar pada **76 tanggal kejadian unik (`2026-01-08` s.d. `2026-12-01`)**, dengan **53 entri `HISTORICAL`** berasal dari rentang kejadian `2026-01-08` s.d. `2026-09-14` (`100%` konsisten dengan `bmkg_earthquakes.event_time_utc`, meliputi Mw `4.52–7.60` termasuk gempa besar `EQ-2026-00911` Mw `7.60` Bitung pada `2026-04-01` serta *lead time* `1.99–335.10 jam`).

![Distribusi Baris public.case_analysis per Tanggal Kejadian Aktual](../gambar/distribusi_case_analysis_per_tanggal.png)

---

## Tahap 6 — Notifikasi HTML & Eksplorasi Interaktif *Read-Only* di Dashboard `[FAKTA TERVERIFIKASI]`

1. **Pengiriman Peringatan Ganda:** Setelah konsolidasi konteks event, `notification_dispatcher.py` mengirim ringkasan Telegram lewat Bot API (`parse_mode: "HTML"` pada baris ke-48) sekaligus antrean tahan-gagal via `pimes-telegram-worker.service` (`SELECT ... FOR UPDATE SKIP LOCKED`, maksimal 5 percobaan). Peringatan formal aktif non-historis juga memicu laporan email HTML lengkap ber-ledger idempoten.
2. **Eksplorasi Web di `https://pimes.online/case-analysis`:**
   - Operator memilih tanggal pada *Case Date Selector* (`/api/v2/case-analysis/dates`), memilih kasus (`/api/v2/case-analysis/cases`), lalu memuat ringkasan sinyal, bukti per-stasiun, 13 tahap jejak (`timeline`), koherensi & skor CNN/GNN, klasifikasi gangguan, peta GeoJSON Leaflet (`/map`), dan kecocokan *ground truth* BMKG (`/ground-truth`) melalui endpoint `GET` murni *read-only*.
   - Pembuatan arsip forensik permanen ke `case_analysis*` atau pembangkitan laporan PDF dilakukan secara sadar oleh operator lewat permintaan `POST` (`/persist` dan `/generate-pdf`).
