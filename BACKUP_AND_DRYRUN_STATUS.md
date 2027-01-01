# Status Backup Penuh & Verifikasi Dry-Run Restore — PIMES V9.5-R

**Tanggal Verifikasi (UTC):** `2027-01-01T08:48:00Z`  
**Repositori:** `https://github.com/sumawan-bmkg/pimes.git`

## 1. Branch & Commit Arsip di GitHub (`[FAKTA TERVERIFIKASI]`)
- **`main`** — Eviden Bab IV, diagram 300 DPI/SVG/PDF, snipet DOCX, `research_synthetic_sandbox/`, `.gitignore`, `.env.example`, dan `system_files/` (kode `/opt/pimes` tersanitasi, `35` unit `systemd`, `pip freeze`, `crontab` tersanitasi; `62` berkas sensitif dikarantina dan dicatat di `system_files/EXCLUDED_BY_SECRET_SCAN.txt`).
- **`backup/encrypted-v95r-20270101T081945Z`** (`6abb68b2043c0da30830363b10e6ad8a86464174`) — Bundel backup penuh terenkripsi AES-256-CBC PBKDF2 (`200.000` iterasi) dalam 2 bagian ≤30 MiB (SHA-256 gabungan: `a3f906ef39e48914f5dbdb0b5c35bb9fdf13e10654c7666c8431fb6274c40f9c`). *Keyfile* disimpan terpisah/offline di luar Git.

## 2. Verifikasi *Dry-Run Restore* PostgreSQL `16.16` (`[FAKTA TERVERIFIKASI]`)
- **Sumber Dump:** `pocc_full_no_owner_acl.dump` (`53.208.742` B, SHA-256: `976d1c91c99084791ab0c17c229d4f842601d7dd1b6334bdc0afdc437c868ce3`).
- **Cluster Uji:** PostgreSQL `16.16` *ephemeral* (port `55432`, tanpa menyentuh produksi port `5432`).
- **Hasil `pg_restore --no-owner --no-acl --exit-on-error`:** exit code **`0`**, durasi **`15` detik**, **`38` tabel dasar** & **`16` view**.

| Tabel / Pemeriksaan | Sumber (`2027-01-01T08:19:48Z`) | Hasil Restore | Status |
|---|---:|---:|---|
| `public.bmkg_earthquakes` | `2.213` | `2.213` | COCOK |
| `public.warnings` | `81` | `81` | COCOK |
| `WRN_HIST_20260901_0901001` | `0` | `0` | COCOK |
| `public.events` | `4.253` | `4.253` | COCOK |
| `public.case_analysis` | `94` | `94` | COCOK |
| `public.warning_ground_truth_matches` | `36.021` | `36.021` | COCOK |
| `↳ MATCHED` (`bmkg_event_id` unik) | `129` (`14`) | `129` (`14`) | COCOK |
| `↳ PENDING` | `16.738` | `16.738` | COCOK |
| `↳ UNMATCHED` | `19.154` | `19.154` | COCOK |
| `↳ FK masuk / view dependen` | `0 / 0` | `0 / 0` | COCOK |
| `public.geomagnetic_space_weather_daily` | `0` | `0` | COCOK |
| `public.predictions` (`azimuth != 0`) | `226.791` (`3.472`) | `226.791` (`3.472`) | COCOK |
| `public.anomaly_registry` | `12.506` | `12.506` | COCOK |

## 3. Guardrail Produksi (`[FAKTA TERVERIFIKASI]`)
- `M0_QUORUM_THRESHOLD = 4` (`case_analysis_engine.py:18`, `spatiotemporal_coherence.py:25`)
- `notification_dispatcher.py:48`: `payload = {"chat_id": channel_id, "text": tg_text, "parse_mode": "HTML"}`
- DB produksi port `5432` tidak tersentuh (`prod_warnings = 81`, `prod_wrn_hist = 0`).

## 4. Item Terbuka (`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`)
- Simpan *keyfile* dekripsi (`D:\backup_pimes_v95r_keys\pimes_v95r_20270101T081945Z.keyfile`) di penyimpanan *offline* terpisah dari arsip `.enc`.
- Siapkan ulang secara aman `62` berkas yang dikarantina di `system_files/EXCLUDED_BY_SECRET_SCAN.txt` (seperti `runtime.yaml`) bila memulihkan ke host baru.
- Data mentah `/opt/pimes/data` (`170G`), `/opt/pimes/venv` (`5.0G`), dan bobot model biner tidak disimpan di GitHub.
- Deduplikasi `PENDING`/`UNMATCHED` & `UNIQUE NULLS NOT DISTINCT`, aktivasi *ingest* `geomagnetic_space_weather_daily` (`0` baris) & *waveform* 1 Hz, serta evaluasi TSTR *holdout* riil.
