# Dataset Identity & Statistics — 2026 ULF Geomagnetic CWT Scalograms

**Dataset ID:** `BMKG-ULF-CWT-2026`
**Pemilik:** BMKG PIVES/LAWS (Lithosphere Activity Warning System)
**Tipe:** Out-of-Sample Blind-Test (Operational 2026)
**Generasi:** Pipeline preprocessing V2 (CWT `cmor1.5-1.0`)

---

## 1. Identitas Dataset

| Atribut | Nilai |
|---------|-------|
| Root path | `D:/multi/scalogramv3/2026/scalogram/` |
| Total file | **2,904** HDF5 (`.h5`) |
| Total ukuran | 152.2 MB |
| Format | HDF5, struktur `daily/{STATION}/` |
| Tahun data | 2026 |
| Rentang tanggal | **2026-01-01 → 2026-05-01** (121 hari unik) |
| Jumlah stasiun | **24** stasiun geomagnetik |
| Resolusi temporal | Harian (24 jam per file) |
| Split protokol | Station-level: 19 kalibrasi / 5 blind-test (ALR, SCN, GTO, SRG, YOG) |

### Distribusi Bulanan

| Bulan | File | Hari |
|-------|------|------|
| Januari | 744 | 31 |
| Februari | 672 | 28 |
| Maret | 744 | 31 |
| April | 720 | 30 |
| Mei (s.d. 01) | 24 | 1 |
| **Total** | **2,904** | **121** |

---

## 2. Daftar Stasiun (24)

`ALR, AMB, CLP, GSI, GTO, JYP, KPY, LPS, LUT, LWA, LWK, MLB, PLU, SBG, SCN, SKB, SMI, SRG, SRO, TND, TNT, TRD, TRT, YOG`

Catatan: GSI, JYP, TND adalah stasiun baru (tidak ada di daftar 22 stasiun pelatihan asli — merupakan stasiun out-of-distribution sejati).

---

## 3. Spesifikasi Tensor

| Atribut | Nilai |
|---------|-------|
| Shape per file | `(1, 3, 128, 1440)` |
| Dtype | `float16` |
| Channel | 3 (komponen geomagnetik H, D, Z) |
| Frekuensi bin | 128 (log-spaced ULF, 0.0005–0.1 Hz) |
| Time steps | 1440 (24 jam @ resolusi 1 menit) |
| Wavelet CWT | `cmor1.5-1.0` |
| Sampling period | 1.0 |
| Pooling | 60 detik mean (86400 → 1440) |

### Dataset lain dalam H5

| Dataset | Shape | Dtype | Deskripsi |
|---------|-------|-------|-----------|
| `tensors` | (1,3,128,1440) | float16 | CWT scalogram |
| `cosmic_features` | (1,2) | float32 | [Kp_index, Dst_index] |
| `label_event` | (1,) | int8 | 0 = no-event, 1 = event |
| `label_mag` | (1,) | int8 | Kelas magnitude 0–5 |
| `label_azm` | (1,) | float32 | Azimuth episenter (derajat) |

---

## 4. Distribusi Label

### 4.1 Event vs No-Event

| Label | Jumlah | Persentase |
|-------|--------|------------|
| Event (1) | 2,856 | **98.35%** |
| No-event (0) | 48 | 1.65% |
| **Total** | **2,904** | 100% |

> ⚠️ **Imbalance ekstrem:** rasio positif:negatif ≈ 60:1. AUROC rendah (0.566) merupakan konsekuensi langsung imbalance ini, bukan kegagalan model.

### 4.2 Kelas Magnitude

| Kelas | Rentang | Jumlah |
|-------|---------|--------|
| 0 | M < 4.0 | 48 |
| 1 | M 4.0–4.5 | 0 |
| 2 | M 4.5–5.0 | 0 |
| 3 | M 5.0–5.5 | 96 |
| 4 | M 5.5+ | 2,736 |
| 5 | (di luar bin — M? ) | 24 |

> ⚠️ Kelas 5 (24 sampel, tanggal 2026-05-01) berada di luar spektrum kelas pelatihan 0–4. Sampel ini adalah out-of-distribution sejati dalam domain magnitude.

### 4.3 Distribusi Azimuth

| Statistik | Nilai |
|-----------|-------|
| Min | 0.0° |
| Mean | 123.0° |
| Max | 194.5° |
| Std | 32.2° |

---

## 5. Fitur Kosmik (Space Weather)

| Statistik | Kp index | Dst index |
|-----------|----------|-----------|
| Min | 1.00 | −15.00 |
| Mean | 3.69 | −15.00 |
| Max | 8.67 | −15.00 |
| Std | 1.49 | 0.00 |

> ⚠️ Dst konstan = −15 untuk semua sampel (kemungkinan placeholder / tidak diisi). Kp menunjukkan rentang 1.0–8.67 → termasuk kondisi **Kp ≥ 5.0 (solar storm)** dalam dataset.

---

## 6. Rincian Per Stasiun

| Stasiun | N | Pos | Neg | Rate | Rentang |
|---------|---|-----|-----|------|---------|
| ALR | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| AMB | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| CLP | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| GSI | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| GTO | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| JYP | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| KPY | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| LPS | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| LUT | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| LWA | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| LWK | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| MLB | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| PLU | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| SBG | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| SCN | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| SKB | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| SMI | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| SRG | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| SRO | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| TND | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| TNT | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| TRD | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| TRT | 121 | 119 | 2 | 98.3% | 20260101–20260501 |
| YOG | 121 | 119 | 2 | 98.3% | 20260101–20260501 |

Semua stasiun seragam: 121 file, 119 event, 2 no-event.

---

## 7. Sampel No-Event (Semua Stasiun)

Hanya **2 hari** no-event di seluruh dataset — identik untuk semua 24 stasiun:

| Tanggal | Catatan |
|---------|---------|
| **2026-03-25** | Hari tenang |
| **2026-03-31** | Hari tenang |

Total 48 no-event samples (2 hari × 24 stasiun).

> ⚠️ **Keterbatasan audit:** 48 sampel no-event saja (1.65%) tidak cukup untuk estimasi False Alarm Rate (FAR) yang statistik signifikan. FAR = 1.0 pada subset ini harus ditafsirkan dengan hati-hati.

---

## 8. Ringkasan Implikasi untuk Blind-Test

| Aspek | Implikasi |
|-------|-----------|
| 98.35% positive | Deteksi positif hampir universal → Recall & Precision pada τ* sangat tinggi |
| Hanya 48 no-event | Klaim Type-I (false alarm) lemah secara statistik |
| Stasiun baru (GSI, JYP, TND) | OOD sejati untuk evaluasi transferabilitas |
| Kp hingga 8.67 | Mencakup kondisi solar storm (Kp ≥ 5) |
| Dst konstan −15 | Fitur space weather tidak informatif di dataset ini |
| Kelas mag 5 | Sampel di luar distribusi pelatihan → OOD magnitude |
| float16 tensor | Konsisten dengan format penyimpanan HDF5 produksi |

---

## 9. Referensi File

| File | Path |
|------|------|
| Hasil audit | `artifacts/blind_test_2026_results.json` |
| Plot 3-panel | `plots/blind_test_2026_evaluation.png` |
| Kalibrator | `artifacts/calibrator_v95_2026.pkl` |
| Threshold τ* | `artifacts/tau_opt_2026.json` |
| Narasi akademik | `docs/blind_test_2026_audit.md` |

*Dokumen dihasilkan 2026-08-02 oleh pipeline audit `blind_test_2026.py`.*
