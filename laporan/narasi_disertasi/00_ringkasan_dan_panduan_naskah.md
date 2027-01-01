# Indeks Naskah Narasi Ilmiah Disertasi — PIMES V9.5-R

**Direktori Khusus:** `d:\opt\pimes\laporan\narasi_disertasi\`  
**Laporan Induk:** [laporan_lengkap_disertasi.md](../laporan_lengkap_disertasi.md)  
**Manifes Eviden:** [MANIFES_EVIDEN_DISERTASI.md](../MANIFES_EVIDEN_DISERTASI.md)  
**Subjek Sistem:** Precursor Intelligence & Monitoring Evaluation System (**PIMES V9.5-R**) — BMKG (`bmkg@10.20.229.43`, `/opt/pimes`, basis data PostgreSQL `pocc`, portal `https://pimes.online/case-analysis`)

---

## 1. Struktur Berkas Naskah `[FAKTA TERVERIFIKASI]`

Folder khusus `narasi_disertasi/` menyimpan naskah narasi ilmiah terstruktur yang disusun langsung dari inspeksi *read-only* kode sumber produksi `/opt/pimes`, definisi skema dan isi basis data PostgreSQL `pocc`, status `systemd`, serta log verifikasi ter-sanitasi:

| Berkas | Cakupan Ilmiah Utama | Rujukan Bab Disertasi |
| --- | --- | --- |
| [00_ringkasan_dan_panduan_naskah.md](./00_ringkasan_dan_panduan_naskah.md) | Indeks naskah, konvensi epistemologis, serta peta keterlacakan artefak & visualisasi | Kata Pengantar / Panduan Lampiran |
| [01_sistem_pimes_arsitektur_basis_data_dan_tata_kelola.md](./01_sistem_pimes_arsitektur_basis_data_dan_tata_kelola.md) | Arsitektur menyeluruh PIMES V9.5-R: orkestrasi daemon `systemd`, topologi 24 stasiun BMKG, skema relasional `pocc` (38 tabel + 16 *view*), subsistem web FastAPI & antarmuka *read-only*, sistem notifikasi HTML + *outbox* transaksional, tata kelola *guardrail* (`quorum >= 4`, `parse_mode: "HTML"`), serta katalog anomali & batas verifikasi | Bab Sistem & Arsitektur Teknis (Bagian A) |
| [02_alur_end_to_end_raw_data_hingga_analisis_prekursor.md](./02_alur_end_to_end_raw_data_hingga_analisis_prekursor.md) | Perjalanan *end-to-end* dari sinyal mentah geomagnetik 1 Hz (`H`, `D`, `Z`) menjadi analisis prekursor: akuisisi SFTP & validasi kesegaran `48 jam`, pra-pemrosesan *Hybrid Gap Strategy* + bandpass Pc3 (`0.022–0.1 Hz`) + *pooling* 60s + skalogram CWT `cmor1.5-1.0` `(3, 128, 1440)`, normalisasi *sliding window* `1–3 detik`, penyandian *Shared Core* `128D` ONNX + kalibrasi ST-LAF & fungsi transfer ULF Hattori (`0.01–0.05 Hz`), *enrichment* PyTorch CNN & Spatial GNN + penolakan derau (*Kp/Dst/Sq*), fusi klaster multi-stasiun, gerbang *M0 Sovereign Authority* (`P_peak >= 0.75 & Quorum >= 4`), rekonsiliasi temporal `event_date` vs `analysis_date`, hingga visualisasi & notifikasi HTML | Bab Metodologi & Alur Pemrosesan Sinyal ke Prekursor (Bagian B) |

---

## 2. Konvensi Epistemologis (Anti-Halusinasi)

Seluruh pernyataan pada naskah di dalam folder ini mematuhi tiga tingkat pelabelan tegas:

1. **`[FAKTA TERVERIFIKASI]`** — Fakta yang diamati secara langsung dari berkas produksi `/opt/pimes/`, keluaran `psql` pada basis data `pocc`, log `journalctl`, respons HTTP endpoint aktual, atau hasil eksekusi skrip verifikasi.
2. **`[TEMUAN/ANOMALI]`** — Ketidaksesuaian, cacat historis, *runtime unit* gagal, inkonsistensi metadata, atau perilaku sistem yang ditemukan selama investigasi dan berdampak pada interpretasi hasil.
3. **`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`** — Aspek yang memerlukan konfirmasi eksternal operator (misalnya inspeksi visual langsung tata letak DOM pada peramban setelah *hard refresh* atau investigasi penyebab kegagalan daemon *batch* yang belum dieksekusi ulang).

---

## 3. Indeks Visualisasi & Tabel Pendukung Terkait `[FAKTA TERVERIFIKASI]`

- **Arsitektur & Guardrail:** [arsitektur_deteksi_guardrail_v95r.png](../gambar/arsitektur_deteksi_guardrail_v95r.png) ([SVG](../gambar/arsitektur_deteksi_guardrail_v95r.svg))
- **Distribusi Tanggal Kejadian Aktual (`event_date` vs `analysis_date`):** [distribusi_case_analysis_per_tanggal.png](../gambar/distribusi_case_analysis_per_tanggal.png), [case_analysis_event_date_distribution.csv](../tabel/case_analysis_event_date_distribution.csv), [case_analysis_event_date_mapping.csv](../tabel/case_analysis_event_date_mapping.csv), dan [event_date_summary.txt](../eviden/event_date_summary.txt)
- **Evaluasi Koherensi & CNN/GNN:** [perbandingan_koherensi_cnn_gnn.png](../gambar/perbandingan_koherensi_cnn_gnn.png) dan [spatiotemporal_case_samples.csv](../tabel/spatiotemporal_case_samples.csv)
- **Kandidat M0 & Sensitivitas Ambang (`quorum >= 4`):** [m0_candidates_comparison.png](../gambar/m0_candidates_comparison.png), [sweep_p_peak_quorum4.png](../gambar/sweep_p_peak_quorum4.png), [candidates.csv](../tabel/candidates.csv), dan [sweep.txt](../eviden/sweep.txt)
- **Status Layanan, DB & Endpoint:** [audit_db.txt](../eviden/audit_db.txt), [audit_service.txt](../eviden/audit_service.txt), [case_analysis_e2e_verification.log](../eviden/case_analysis_e2e_verification.log), [endpoint_verification_status.csv](../tabel/endpoint_verification_status.csv)
