# FLORES Mw 7.68 SCIENTIFIC EVIDENCE MASTER REPOSITORY
================================================================================
REPOSITORY IDENTIFIER : REPO-FLORES-SCIENTIFIC-EVIDENCE-MASTER-20260822
TARGET EARTHQUAKE     : Flores Region Mw 7.68 (Event ID: bmg2026pwtr)
ORIGIN TIME UTC       : 2026-08-14 21:58:24.659276 UTC (04:58:24 WIB)
HIPOSENTER            : Lat -8.41206°, Lon 121.39158°, Kedalaman 14.51 km
TOTAL ARTIFACT FILES  : 318 Files (CSV, MD, PY, JSON, LOG)
SECURITY STATUS       : ALL ARTEFACTS SHA256-VERIFIED AND IMMUTABLE
================================================================================

### STRUKTUR FOLDER EVIDEN ILMIAH:

1. **`01_RAW_TELEMETRY_AND_QC/`**:
   Data deret waktu mentah komponen H, D, Z 1 Hz stasiun ALR dan LUT, log kelengkapan telemetri (100.00%), audit gap, dan audit kesehatan magnetometer.
2. **`02_SPECTRAL_AND_POLARIZATION/`**:
   Analisis spektral daya Welch PSD, target band ULF PC3 (0.01–0.05 Hz), rasio Z/H dan log10(Z/H), dekomposisi CWT scalogram, eliptisitas, dan sudut polarisasi.
3. **`03_SQ_REMOVAL_AND_RESIDUALS/`**:
   Hasil pengujian 5 metode independen eliminasi ayunan harian Solar Quiet (Sq), analisis residual stasioner ΔH_res dan ΔZ_res.
4. **`04_REGIONAL_COMMON_MODE/`**:
   Dekomposisi PCA, FastICA, subnetwork 11 stasiun Indonesia Timur, dan diferensial stasiun referensi barat (SBG & SCN).
5. **`05_SPACE_WEATHER_EXCLUSION/`**:
   Deret indeks Kp, Dst, AE, angin surya, dan log isolasi eksklusi badai ionosfer 2–3 Agustus 2026.
6. **`06_BLIND_CONTROLS_AND_STATISTICS/`**:
   Hasil uji buta kontrol negatif (20 kontrol, 500 kontrol, 1.000 kontrol matched), perhitungan exact empirical p-value, dan block bootstrap.
7. **`07_HEAD_TO_HEAD_TP_VS_FLORES/`**:
   Matriks perbandingan head-to-head Flores vs 224 True Positives, TP Dangkal (<20km), 20 TP Paling Lemah, dan pemisahan statistik TP vs FN.
8. **`08_PIPELINE_AND_COUNTERFACTUALS/`**:
   Penelusuran silsilah komputasi tensor, logit, soft physics gate, atribusi node GNN, dan 6 skenario kontrafaktual data riil.
9. **`09_EXECUTIVE_REPORTS_AND_VERDICTS/`**:
   Seluruh berkas laporan komprehensif (.md & .json), ringkasan eksekutif, pohon keputusan root cause, dan sintesis ilmiah akhir.
10. **`10_PYTHON_REPRODUCTION_SCRIPTS/`**:
    Seluruh berkas skrip Python (.py) untuk reproduksi independen clean-room.
11. **`11_AUDIT_LOGS_AND_MANIFESTS/`**:
    Daftar silsilah data masukan, snapshot konfigurasi runtime, dan master manifest SHA256.
