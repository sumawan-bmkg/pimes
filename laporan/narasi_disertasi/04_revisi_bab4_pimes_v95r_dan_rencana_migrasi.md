# Paket Perbaikan Disertasi Bab IV — PIMES V9.5-R (Audit *Read-Only* & Rencana Migrasi *Backup-First*)

**Waktu Audit (UTC):** `2026-12-29T23:33:03Z`  
**Host / Basis Data:** `bmkg@precursor` (`10.20.229.43`), `PostgreSQL 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)`, DB `pocc`  
**Mode Eksekusi:** *Read-only* murni (nol mutasi DB, nol perubahan kode produksi, nol perubahan guardrail)

---

## 0. Guardrail & Status Awal Terverifikasi

- **`[FAKTA TERVERIFIKASI]`** `/opt/pimes/laws/runtime/notification_dispatcher.py` baris ke-48:
  `payload = {"chat_id": channel_id, "text": tg_text, "parse_mode": "HTML"}`
- **`[FAKTA TERVERIFIKASI]`** `M0_QUORUM_THRESHOLD = 4` aktif pada `/opt/pimes/web/case_analysis_engine.py:18` dan `/opt/pimes/web/spatiotemporal_coherence.py:25` (`quorum >= 4`).
- **`[FAKTA TERVERIFIKASI]`** Hitungan baris `public`: `warnings = 81` (`WRN_HIST_20260901_0901001 = 0`), `events = 4.253`, `case_analysis = 94`, `bmkg_earthquakes = 2.209`, `warning_ground_truth_matches = 34.767`.

---

## 1. Validasi Forensik `warning_ground_truth_matches` (Tugas 1)

| `match_status` | `total_rows` | `distinct_nonnull_pairs` | `distinct_warning_id` | `distinct_bmkg_event_id` | `null_bmkg_event_id_rows` |
|---|---:|---:|---:|---:|---:|
| `MATCHED` | `129` | `129` | `70` | `14` | `0` |
| `PENDING` | `16.738` | `62` | `62` | `0` | `16.738` |
| `UNMATCHED` | `17.900` | `11` | `11` | `0` | `17.900` |

- **`[TEMUAN/ANOMALI]` Dampak `NULL != NULL`:** Constraint `UNIQUE (warning_id, bmkg_event_id)` gagal menahan duplikasi pada `PENDING` (`16.738` baris dari `62` kunci) dan `UNMATCHED` (`17.900` baris dari `11` kunci) karena seluruhnya memiliki `bmkg_event_id IS NULL`.
- **`[TEMUAN/ANOMALI]` Pseudoreplikasi *many-to-one* pada `MATCHED`:** `129` baris `MATCHED` berasal dari hanya `14` gempa unik (`BMKG-20261206060318-b1b078` = `56` peringatan; `BMKG-20261209180121-d3750a` = `56` peringatan; gabungan **`112/129 = 86,8%`**).

### Tabel Kejadian Unik `MATCHED` (Peringatan Paling Awal per `bmkg_event_id`, `[FAKTA TERVERIFIKASI]`)

| `bmkg_event_id` | `mag` | `depth_km` | `lead_s` | `lead_h` | `dist_km` | `warn_prob` | `e_peak_prob` | `n_warnings` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `BMKG-20260901105310-5b2331` | `4.3` | `5.0` | `61503.0` | `17.0842` | `442.22` | `0.7500` | `0.7500` | `1` |
| `BMKG-20260905105915-98a3c8` | `4.9` | `21.0` | `407468.0` | `113.1856` | `197.96` | `0.7500` | `0.7500` | `1` |
| `BMKG-20260909002323-9eb03b` | `4.4` | `28.0` | `714916.0` | `198.5878` | `167.33` | `0.7500` | `0.7500` | `1` |
| `BMKG-20261019101056-3bcc6c` | `4.7` | `5.0` | `79856.0` | `22.1822` | `467.60` | `0.6434` | `0.6434` | `1` |
| `BMKG-20261103114349-d2e65d` | `4.2` | `10.0` | `690229.0` | `191.7303` | `345.31` | `0.7913` | `0.7913` | `1` |
| `BMKG-20261103153750-2c74b9` | `4.8` | `87.0` | `963470.0` | `267.6306` | `297.87` | `0.7106` | `0.7106` | `1` |
| `BMKG-20261103202835-969f70` | `4.1` | `6.0` | `894515.0` | `248.4764` | `58.50` | `0.6980` | `0.6980` | `1` |
| `BMKG-20261106190701-4c4fc8` | `4.9` | `10.0` | `1062421.0` | `295.1169` | `477.78` | `0.6333` | `0.6333` | `2` |
| `BMKG-20261112191440-7f3b7f` | `4.6` | `17.0` | `976480.0` | `271.2444` | `428.53` | `0.6254` | `0.6254` | `1` |
| `BMKG-20261121195218-b83073` | `4.2` | `55.0` | `1065138.0` | `295.8717` | `324.44` | `0.6426` | `0.6426` | `1` |
| `BMKG-20261125120811-ee7d29` | `5.5` | `56.0` | `1123691.0` | `312.1364` | `392.19` | `0.6336` | `0.6336` | `3` |
| `BMKG-20261127192805-0ac6f1` | `4.3` | `4.0` | `1063685.0` | `295.4681` | `169.47` | `0.6986` | `0.6986` | `3` |
| `BMKG-20261206060318-b1b078` | `5.1` | `595.0` | `611318.99` | `169.8108` | `366.30` | `0.7725` | `0.0000` | `56` |
| `BMKG-20261209180121-d3750a` | `5.3` | `10.0` | `913601.99` | `253.7783` | `221.37` | `0.7500` | `0.0000` | `56` |

*(Catatan `[TEMUAN/ANOMALI]`: pada dua klaster `n_warnings = 56`, peringatan paling awal memiliki `warn_prob` tinggi (`0.7725` dan `0.7500`) tetapi `events.peak_probability = 0.0000` akibat ketidakseragaman pengisian kolom skor pada tabel `events`.)*

---

## 2. Uji Korelasi Magnitudo Dua Lapis: Raw vs. Deduplicated (Tugas 2)

| Pasangan Variabel | Level | `n` | Spearman $\rho$ | $p$ ($\rho$) | Kendall $\tau$-b | $p$ ($\tau$-b) | Catatan |
|---|---|---:|---:|---:|---:|---:|---|
| `mag` vs `lead_h` | Raw `MATCHED` | `129` | `+0.628583` | `<0.000001` | `+0.589756` | `<0.000001` | **Artifak klaster 2 gempa (`112/129`)** |
| `mag` vs `lead_h` | Dedup (earliest) | `14` | `+0.092614` | `0.752840` | `+0.067049` | `0.741433` | Tidak signifikan |
| `mag` vs `lead_h` | Dedup (median) | `14` | `-0.178612` | `0.541239` | `-0.089398` | `0.659980` | Tidak signifikan (tanda berbalik) |
| `mag` vs `dist_km` | Raw `MATCHED` | `129` | `-0.535621` | `<0.000001` | `-0.511318` | `<0.000001` | **Artifak klaster 2 gempa (`112/129`)** |
| `mag` vs `dist_km` | Dedup (earliest) | `14` | `+0.297686` | `0.301291` | `+0.223495` | `0.271396` | Tidak signifikan (tanda berbalik) |
| `mag` vs `dist_km` | Dedup (median) | `14` | `+0.260200` | `0.368959` | `+0.178796` | `0.378923` | Tidak signifikan (tanda berbalik) |
| `mag` vs `warn_prob` | Raw `MATCHED` | `129` | `-0.102183` | `0.249196` | `-0.080694` | `0.251561` | Tidak signifikan |
| `mag` vs `warn_prob` | Dedup (earliest) | `14` | `-0.044594` | `0.879681` | `0.000000` | `1.000000` | Tidak signifikan |
| `mag` vs `warn_prob` | Dedup (median) | `14` | `-0.274945` | `0.341428` | `-0.182860` | `0.375629` | Tidak signifikan |
| `mag` vs `e_peak_prob` | Raw `MATCHED` | `129` | `-0.121906` | `0.168745` | `-0.096399` | `0.170677` | Tidak signifikan |
| `mag` vs `e_peak_prob` | Dedup (earliest) | `14` | `-0.534369` | `0.049007` | `-0.365720` | `0.076402` | **Bias nol `e_peak_prob = 0.0` pada 2 gempa M≥5** |
| `mag` vs `e_peak_prob` | Dedup (median) | `14` | `-0.274945` | `0.341428` | `-0.182860` | `0.375629` | Tidak signifikan |

**Uji Mann-Whitney U (`M >= 5.0` vs `M < 5.0`, `[FAKTA TERVERIFIKASI]`):**
- Dedup earliest (`n1 = 3` vs `n2 = 11`): `lead_h` `U = 20.0, p = 0.659341`; `dist_km` `U = 18.0, p = 0.884615`; `warn_prob` `U = 20.5, p = 0.581607` (seluruhnya tidak signifikan).
- Raw `MATCHED` (`n1 = 115` vs `n2 = 14`): `lead_h` `U = 707.0, p = 0.426334`; `dist_km` `U = 874.0, p = 0.570625`; `warn_prob` `U = 613.5, p = 0.147113` (seluruhnya tidak signifikan).

---

## 3. Audit Azimuth, Waveform 1 Hz, dan Normalisasi Loss (Tugas 3)

- **`[FAKTA TERVERIFIKASI]` Waveform 1 Hz di skema `public`:** Tidak ditemukan tabel *waveform* 1 Hz atau kolom `sample_rate`/`hz`/`waveform` di skema `public` `pocc`. Satu-satunya tabel indeks cuaca antariksa/geomagnetik adalah `public.geomagnetic_space_weather_daily` (kolom: `kp`, `dst`, `kp_min`, `kp_max`, `kp_mean`, `dst_min`, `dst_max`, `dst_mean`).
- **`[FAKTA TERVERIFIKASI]` & `[TEMUAN/ANOMALI]` Anomali nilai statis pada `get_latest_cosmic_indices()`:**
  Pada `/opt/pimes/laws/runtime/laws_stlaf_production_runner.py` baris `89–91`:
  ```python
  def get_latest_cosmic_indices(conn) -> tuple[float, float]:
      """Retrieve latest Kp and Dst cosmic indices or standard geomagnetic baseline."""
      return 2.7, -12.0
  ```
  Parameter `conn` tidak digunakan sehingga setiap siklus inferensi produksi menerima pasangan konstan `(Kp = 2.7, Dst = -12.0)` alih-alih nilai dinamis terbaru dari `public.geomagnetic_space_weather_daily`.
- **Formula normalisasi `Kp` dan `Dst` ke `[0, 1]` untuk Bab IV:**
  $$\tilde{K}_p = \operatorname{clip}\!\left(\frac{K_p}{9.0},\ 0,\ 1\right), \qquad \widetilde{\mathrm{Dst}} = \operatorname{clip}\!\left(\frac{|\min(\mathrm{Dst},\ 0)|}{250.0},\ 0,\ 1\right)$$
  (pada nilai statis `(2.7, -12.0)`, penalti ternormalisasi menjadi konstan $\tilde{K}_p = 0{,}30$ dan $\widetilde{\mathrm{Dst}} = 0{,}048$, sehingga *gradient* sensitivitas terhadap badai geomagnetik aktual belum aktif pada jalur produksi tersebut).
- **`[FAKTA TERVERIFIKASI]` CRNN Bridge:** Pencarian berkas aktif di luar direktori `archive/`/`backups/`/`verification/` mengembalikan **0 berkas** bertipe `*crnn*` atau `CRNNBridge`, mengonfirmasi bahwa arsitektur CRNN Bridge **tidak** menjadi bagian dari jalur otoritas kuorum produksi (`M0_QUORUM_THRESHOLD = 4`).

---

## 4. Draf Revisi Bab IV (Siap Tempel ke Naskah Disertasi)

### 4.1 Subbab (a) — Error Azimuth (Dikunci sebagai Analisis Sensitivitas / Studi Kasus)
> Evaluasi galat azimuth pada basis data operasional `pocc` belum dapat digeneralisasi ke seluruh kohort karena **`[FAKTA TERVERIFIKASI]`** `public.predictions.azimuth` bernilai `0` pada `98,44%` baris (`3.472/222.597` non-zero), kolom DCA pada `public.anomaly_registry` hanya terisi `1/12.506` baris, `public.oaf_evidence.dca_direction` bernilai konstan `"NE"` (`1.501` baris), serta tidak ditemukan tabel *waveform* 1 Hz di skema `public`. Oleh karena itu, **`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`** analisis arah/azimuth dalam disertasi ini dikunci sebagai **studi kasus/analisis sensitivitas** sampai kalibrasi orientasi sensor H/D/Z dan pencatatan sudut balik bebas ambiguitas $180^\circ$ ($\Delta\theta_{180}$) tersedia secara kontinu.

### 4.2 Subbab (b) — Geomagnetic Penalty Loss Ternormalisasi
> Untuk menghindari dominasi skala fisik indeks geomagnetik ($K_p \in [0, 9]$ dan $\mathrm{Dst}$ dalam nT), penalti geomagnetik pada perumusan *loss* dinormalisasi ke rentang $[0, 1]$ melalui $\tilde{K}_p = \operatorname{clip}(K_p/9{,}0, 0, 1)$ dan $\widetilde{\mathrm{Dst}} = \operatorname{clip}(|\min(\mathrm{Dst}, 0)|/250{,}0, 0, 1)$. Namun, audit kode produksi mengungkap **`[TEMUAN/ANOMALI]`** bahwa `get_latest_cosmic_indices(conn)` pada `/opt/pimes/laws/runtime/laws_stlaf_production_runner.py:89–91` mengembalikan nilai statis `(2.7, -12.0)` tanpa membaca `public.geomagnetic_space_weather_daily`. Konsekuensinya, validasi dinamis penalti geomagnetik pada data badai aktual ditandai sebagai **`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`** dan menjadi prioritas integrasi berikutnya.

### 4.3 Subbab (c) — Pemisahan CRNN Bridge dari Otoritas Kuorum
> Pada PIMES V9.5-R, mekanisme pengambilan keputusan peringatan formal tetap dikendalikan secara deterministik oleh gerbang kuorum multi-stasiun **`M0_QUORUM_THRESHOLD = 4`** (`quorum >= 4`, **`[FAKTA TERVERIFIKASI]`** pada `case_analysis_engine.py:18` dan `spatiotemporal_coherence.py:25`) dengan kanal notifikasi `parse_mode: "HTML"` (`notification_dispatcher.py:48`). Modul `CRNN Bridge` dipisahkan sepenuhnya dari jalur otoritas kuorum (**`[FAKTA TERVERIFIKASI]`**: 0 berkas aktif `*crnn*` pada jalur produksi), sehingga model sekuensial/deep learning hanya berfungsi sebagai lapisan pengayaan (*enrichment*) penelitian tanpa wewenang menurunkan ambang kuorum.

### 4.4 Subbab (d) — Akurasi & Korelasi Magnitudo Dua Lapis (*Raw* vs. *Deduplicated*)
> Evaluasi hubungan magnitudo terhadap `lead_h`, `dist_km`, dan probabilitas peringatan wajib disajikan dalam dua lapis untuk mencegah kesimpulan semu akibat pseudoreplikasi *many-to-one*. Pada lapis baris mentah (`MATCHED`, `n = 129`), **`[TEMUAN/ANOMALI]`** `112/129` baris (`86,8%`) berasal dari hanya dua gempa BMKG (`BMKG-20261206060318-b1b078`, M`5.10`, `n = 56`; `BMKG-20261209180121-d3750a`, M`5.30`, `n = 56`), sehingga korelasi tampak sangat signifikan ($\rho = +0{,}629$ untuk `lead_h`, $\rho = -0{,}536$ untuk `dist_km`, $p < 10^{-6}$). Setelah dideduplikasi ke lapis kejadian unik (`n = 14` `bmkg_event_id`, **`[FAKTA TERVERIFIKASI]`**), seluruh korelasi terhadap `lead_h` ($\rho = +0{,}093$, $p = 0{,}753$), `dist_km` ($\rho = +0{,}298$, $p = 0{,}301$), dan `warn_prob` ($\rho = -0{,}045$, $p = 0{,}880$) menjadi **tidak signifikan**. Uji Mann-Whitney U (`M >= 5.0` vs `M < 5.0`) pun tidak signifikan baik pada lapis unik (`n1 = 3`, `n2 = 11`, semua $p \ge 0{,}582$) maupun lapis mentah (`n1 = 115`, `n2 = 14`, semua $p \ge 0{,}147$). Anomali korelasi negatif marginal pada `e_peak_prob` earliest ($\rho = -0{,}534$, $p = 0{,}049$) disebabkan oleh nilai `0.0000` pada dua klaster M$\ge$5 tersebut dan tidak muncul pada agregasi median ($\rho = -0{,}275$, $p = 0{,}341$). Dengan demikian, tidak ditemukan bukti statistik kuat adanya ketergantungan linear/monotonik sederhana antara magnitudo dan *lead time* atau jarak pada sampel `n = 14` (*range censoring* M`4.1–5.5`).

---

## 5. *Checklist* Rencana Migrasi Non-Destruktif *Backup-First* (`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`)

> *Catatan: Seluruh langkah berikut **belum dieksekusi** (sesi ini murni read-only) dan wajib mendapat persetujuan eksplisit sebelum dijalankan di host produksi.*

- [ ] **1. Backup penuh & verifikasi SHA-256:** Jalankan `pg_dump -Fc -h 127.0.0.1 -U bmkg -d pocc -t public.warning_ground_truth_matches -f <backup>.dump` dan simpan hash `sha256sum` sebelum menyentuh tabel.
- [ ] **2. Hentikan sementara timer penulis:** `systemctl stop pimes-ground-truth.timer` (jangan ganggu `pimes-web.service`).
- [ ] **3. Arsip & deduplikasi terkendali `PENDING`/`UNMATCHED`:** Simpan baris duplikat `(warning_id, match_status)` ke tabel arsip read-only sebelum merapikan ke 1 baris terbaru per kunci unik.
- [ ] **4. Tutup celah `NULL != NULL` (PostgreSQL `16.16` mendukung keduanya):**
  - Opsi A (disarankan): `CREATE UNIQUE INDEX CONCURRENTLY idx_wgtm_unique_null_bmkg ON public.warning_ground_truth_matches (warning_id, match_status) WHERE bmkg_event_id IS NULL;`
  - Opsi B: ganti `unique_warning_bmkg_event` menjadi `UNIQUE NULLS NOT DISTINCT (warning_id, bmkg_event_id)` (cek kompatibilitas `ON CONFLICT` pada `pimes_ground_truth_engine.py`).
- [ ] **5. Perbaikan `get_latest_cosmic_indices(conn)`:** Hubungkan ke baris terbaru `public.geomagnetic_space_weather_daily` dengan *fallback* aman + penanda flag `is_fallback` agar nilai statis `(2.7, -12.0)` tidak terpakai diam-diam.
- [ ] **6. Verifikasi guardrail pasca-migrasi:** Pastikan `M0_QUORUM_THRESHOLD = 4`, baris ke-48 `notification_dispatcher.py` tetap `parse_mode: "HTML"`, `warnings = 81` (`WRN_HIST_20260901_0901001 = 0`), dan perbarui `MANIFES_EVIDEN_DISERTASI.md` beserta hash SHA-256 seluruh artefak baru.
