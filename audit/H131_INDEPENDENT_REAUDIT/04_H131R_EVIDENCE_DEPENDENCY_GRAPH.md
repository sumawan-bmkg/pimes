# H131R EVIDENCE DEPENDENCY GRAPH & PROVENANCE MAP
================================================================================
AUDIT IDENTIFIER: H131-COMPLETE-EVIDENCE-INDEPENDENT-REAUDIT
================================================================================

### 1. FILE PRIMER (GROUND TRUTH LEVEL 0):
- `H131_00_EVIDENCE_MANIFEST.csv`: Mendefinisikan silsilah SHA256 file data mentah telemetri 1 Hz stasiun ALR (`ALR_1hz.sec`), LUT (`LUT_1hz.sec`), dan 24 stasiun nasional.
- `H131_13_INSTRUMENT_DATA_QUALITY_AUDIT.csv`: Audit integritas perangkat keras dan log sensor.

### 2. FILE TURUNAN TINGKAT 1 (STATISTIK GELOMBANG & SPEKTRAL):
- `H131_01_RAW_SIGNAL_MULTIRESOLUTION.csv`: Momen statistik deret waktu mentah multi-resolusi (1s s.d. 24h).
- `H131_04_ALR_ZH_MULTISCALE_FORENSICS.csv` & `H131_05_LUT_ZH_MULTISCALE_FORENSICS.csv`: Rasio Z/H dan log10(Z/H) multiskala.
- `H131_07_MULTIBAND_SPECTRAL_FORENSICS.csv`: Estimasi densitas spektral daya Welch & Multitaper PSD (0.001–0.10 Hz).
- `H131_09_POLARIZATION_FORENSICS.csv`: Matriks kovarians polarisasi vektor H, D, Z.

### 3. FILE TURUNAN TINGKAT 2 (KONTROL SPASIAL, JARINGAN & CUACA ANTARIKSA):
- `H131_10_ALR_LUT_DIFFERENTIAL_FORENSICS.csv`: Diferensial stasiun terdekat.
- `H131_11_24STATION_NETWORK_RESIDUAL_AUDIT.csv`: Residu terhadap median jaringan 24 stasiun nasional.
- `H131_12_SPACE_WEATHER_ADVERSARIAL_AUDIT.csv`: Penyelarasan indeks Kp, Dst, AE, dan angin surya.

### 4. FILE TURUNAN TINGKAT 3 (BENCHMARKING & KONTRAFAKTUAL):
- `H131_14_RAW_TO_DECISION_SIGNAL_TRACE.csv` & `H131_15_PREPROCESSING_SIGNAL_LOSS_MATRIX.csv`: Penelusuran retensi energi pipeline.
- `H131_18_FLORES_VS_TRUE_POSITIVE_HEAD_TO_HEAD.csv`: Matriks head-to-head 224 True Positives vs Flores.
- `H131_20_SIGNAL_SEPARABILITY_AUDIT.csv`: Analisis jarak Mahalanobis dan overlap distribusi.

### 5. FILE LAPORAN & KEPUTUSAN SINTESIS:
- `H131_23_PRE_REGISTERED_VERDICT.md` -> `H131_25_EXECUTIVE_FORENSIC_REPORT.md` -> `H131_26_FINAL_VERDICT.json`.
