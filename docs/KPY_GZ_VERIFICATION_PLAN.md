# Rencana Verifikasi Biner `*.KPY` & `*.gz` serta Kalibrasi/Orientasi H/D/Z

**Basis Audit:** `2027-01-01T09:46:16Z` (inventarisasi `/opt/pimes/data/raw`) dan `2027-01-01T09:50:15Z` (pemindaian referensi lokal/remote)  
**Host / Path:** `bmkg@precursor`, `/opt/pimes/data/raw` (`61` subdirektori stasiun)  
**Base Commit `main`:** `f9a8c870412b51b07feb8178ad9b6c913fbd2e85`  
**Status Eksekusi:** Rencana *read-only* — **`0` mutasi DB `pocc`**, **`0` perubahan kode produksi**, **`0` modifikasi `/opt/pimes/data/raw`**.

---

## 1. Ringkasan Temuan Referensi Lokal & Remote

### 1.1 Referensi yang Tersedia (`[FAKTA TERVERIFIKASI]`)
- `initial/dst.txt`: memuat header `IAGA-2002` untuk indeks **`DST`** (bukan format biner stasiun `S*`/`F*`).
- `/opt/pimes/shadow_v95/payloads/ALR.json`: memuat *array* `raw_h` bernilai riil (`~34.728–41.256`), mengindikasikan pernah ada jalur konversi *legacy* untuk stasiun `ALR`, tetapi kode *decoder* biner `0TIR`/`0ALR` tidak ditemukan di modul aktif `laws/runtime/core`.
- `1dep_ready/laws/preprocessing_bundle/core/signal_processing.py:371` & `deployv8/deploy/scripts/preprocessing/signal_processing.py:371`: hanya komentar tampilan *"like intermagnet"*.
- `/opt/pimes/laws/runtime/validation/rdmc/DEEP_CATALOG.json`: mencatat ukuran standar **`576004` B** pada berkas `Nowrec/F*.GSI` (selaras dengan `F*.KPY`).
- `/opt/pimes/laws/runtime/laws_stlaf_production_runner.py:48-65`: daftar `CANONICAL_STATIONS` dan `STATION_COORDS`, termasuk **`"KPY": (-3.67999, 102.582)`** (baris `58`).
- `/opt/pimes/laws/runtime/core/parser.py:4`: hanya mengimplementasikan `CSVParser` (komentar: *"Future parsers for NetCDF/miniseed/binary can be added here"*).
- `/opt/pimes/laws/runtime/core/processors.py:88-112`: `BaselineCorrectionProcessor` (baris `96`: `# ponytail: implement baseline removal`) dan `TrendRemovalProcessor` (baris `110`: `# ponytail: implement trend removal`) masih berstatus *stub*.

### 1.2 Referensi yang Tidak Ditemukan (`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`)
- Tidak ditemukan spesifikasi resmi *layout* byte `0TIR` / `0ALR`, definisi kanal `H/D/Z` vs `X/Y/Z`, faktor skala *counts → nT*, maupun matriks kalibrasi/orientasi di `D:\opt\pimes` maupun `/opt/pimes` di luar arsip/backup/venv.

---

## 2. Matriks Verifikasi Biner Sandbox (*Read-Only*)

Seluruh pengujian wajib dijalankan di *sandbox* terpisah tanpa menulis ke `/opt/pimes/data/raw` maupun tabel produksi DB `pocc`.

| Pola Arsip | Cakupan & Struktur Terverifikasi | Prosedur Uji *Reverse-Engineering* | Kriteria Lolos (*Pass Gate*) |
|---|---|---|---|
| **`S*.KPY`** | `5` berkas *top-level* di `/opt/pimes/data/raw/KPY/`; `1.473.123` B = **`3 + 1.440 × 1.023`**, header `0TIR` (`2026-12-29 00:00`) | 1) Validasi *magic bytes* `0x00 0x30` + kode stasiun + `YY MM DD HH MM` pada tiap blok `1.023` B.<br>2) Uji *endianness* (LE vs. BE) dan lebar word (`int16`/`int24`/`int32`) pada `60 × 17` B/menit.<br>3) Hitung rasio byte *sentinel* `0x7fff`/`0x7fffff` per hari & per kanal. | Semua `1.440` blok menit berurutan (`Δt = 60 s`); sampel non-sentinel kontinu secara fisis tanpa *wrap-around*; rasio sentinel terdokumentasi eksplisit. |
| **`S*.ALR.gz`** | `730` berkas di `/opt/pimes/data/raw/ALR/SData/*/`; `415.730` B terkompresi → **`1.473.123` B** dekompresi, header `0ALR` (`2026-12-31 00:00`) | 1) Dekompresi *streaming* di memori (`gzip.open`, tanpa dekompresi permanen ke disk).<br>2) Bandingkan blok `1.023` B terhadap referensi `ALR.json` (`raw_h` ~`34.728–41.256`) untuk menguji hipotesis *offset* & *scale factor*. | `CRC` gzip valid; kanal utama hasil *decode* berkorelasi tinggi (*r ≥ 0.99*) terhadap *trace* referensi tanpa *clipping*. |
| **`F*.KPY`** | `26.957` berkas di `/opt/pimes/data/raw/KPY/Nowrec/`; `576.004` B = **`4 + 36.000 × 16`**, header LE `YYYY MM DD` (`10 Hz`/jam) | 1) Validasi header 4 B tanggal + urutan `(HH, MM, SS, tick)` per rekaman `16` B.<br>2) Verifikasi `Δtick = 0.1 s` (`3.600 s × 10 Hz`).<br>3) Karantina non-destruktif berkas **`0` B** (mis. `F24011500.KPY`) dan berkas dengan ukuran `!= 576.004` B ke daftar `CORRUPT_OR_TRUNCATED`. | Seluruh berkas lolos memiliki `36.000` rekaman berurutan tanpa lompatan waktu; seluruh berkas `0` B / terpotong tercatat tanpa dihapus destruktif. |

**Catatan Anomali `[TEMUAN/ANOMALI]`:**
- Sampel `KPY/S261229.KPY` dipenuhi *sentinel* `0x7fff`/`0x7fffff` pada awal dan akhir berkas.
- Sampel `KPY/Nowrec/F24011500.KPY` berukuran **`0` byte** (kosong/korup).

---

## 3. Gerbang Kalibrasi, Orientasi H/D/Z, TSTR & Fallback

1. **Gerbang 1 — Kalibrasi & Orientasi H/D/Z (`BLOCKED`):**
   - Verifikasi polaritas (`+H` utara magnetik, `+D` timur/deklinasi, `+Z` ke bawah), satuan (`nT`), dan *scale factor* terhadap data pembanding observatorium (mis. *INTERMAGNET* / katalog BMKG).
   - Implementasi `BaselineCorrectionProcessor` (`processors.py:96`) dan `TrendRemovalProcessor` (`processors.py:110`) di *sandbox* terlebih dahulu menggunakan uji hari tenang (`Kp < 2`).
2. **Gerbang 2 — Evaluasi *Holdout* Riil & TSTR:**
   - Klaim *waveform* 1 Hz terkalibrasi dan *azimuth* operasional dilarang digunakan untuk otoritas peringatan sebelum lolos evaluasi *holdout* riil bebas kebocoran (`UNIQUE NULLS NOT DISTINCT` aktif pada `warning_ground_truth_matches`).
   - Evaluasi *Train-on-Synthetic, Test-on-Real* (TSTR) hanya dilaksanakan setelah spesifikasi kanal H/D/Z terverifikasi dan `public.geomagnetic_space_weather_daily` terisi data aktual.
3. **Gerbang 3 — Syarat Evaluasi Ulang Fallback `(2.7, -12.0)`:**
   - Fallback statis `(2.7, -12.0)` pada `/opt/pimes/laws/runtime/laws_stlaf_production_runner.py:89-91` **wajib dipertahankan** hingga: (a) timer *ingest* **NOAA SWPC** (`Kp` & `kyoto-dst` = **`HTTP 200`**) berjalan stabil ke `public.geomagnetic_space_weather_daily`, (b) kualitas & kelengkapan tanggal tervalidasi, dan (c) fallback tetap ada sebagai *safety net* eksplisit bila kueri DB kosong/gagal.

---

## 4. Daftar Bukti Eksternal Wajib dari Pihak Instrumen / BMKG `[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`

1. **Manual resmi *data logger* & spesifikasi format biner `S*` (`0TIR`/`0ALR`, `1.473.123` B) serta `F*` (`576.004` B):** peta *bit/byte* kanal, *endianness*, kode *sentinel* resmi, dan rumus konversi *counts → nT*.
2. **Log instalasi & lembar kalibrasi per stasiun** (prioritas: `KPY`, `ALR`, `YOG`, `LWA`, `MLB`, `SMG`, `GSI`, `SBG`): orientasi sumbu sensor (`H/D/Z` vs `X/Y/Z`), sudut *azimuth*/deklinasi instalasi, riwayat penggantian/kalibrasi sensor, dan *baseline* referensi.
3. **Kebijakan arsip berkas kosong/korup** (seperti `F24011500.KPY`, `0` B) serta akses data pembanding observatorium (*INTERMAGNET* / jaringan BMKG).
4. **Konfirmasi firewall/DNS keluar ke `kp.gfz-potsdam.de` (`000ERR`)** bila sumber GFZ diperlukan sebagai cadangan di samping NOAA SWPC (`HTTP 200`).

---

## 5. Guardrail Inti yang Wajib Terjaga (`[FAKTA TERVERIFIKASI]`)

- `M0_QUORUM_THRESHOLD = 4` di `/opt/pimes/web/case_analysis_engine.py:18` dan `/opt/pimes/web/spatiotemporal_coherence.py:25`.
- `/opt/pimes/laws/runtime/notification_dispatcher.py:48`: `payload = {"chat_id": channel_id, "text": tg_text, "parse_mode": "HTML"}`.
- `WRN_HIST_20260901_0901001 = 0`, `CRNN_ACTIVE = 0`, fallback `(2.7, -12.0)` tetap di `laws_stlaf_production_runner.py:89-91`.
- Cabang `backup/encrypted-v95r-20270101T081945Z`, `backup/encrypted-v1-v2-20270101`, `mirror/deployprecursor-main-20270101`, dan `mirror/deployprecursor-main-20270101-kpy-gz` tidak ditimpa.
