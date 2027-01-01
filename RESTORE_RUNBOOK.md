# RESTORE RUNBOOK — PIMES V9.5-R (Portable Off-Host Backup & Restore)

**Status:** `[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]` untuk komponen *live remote* (`10.20.229.43:22` *timed out* saat eksekusi ini berlangsung).  
**Lingkup Arsip Lokal:** Kode sumber inti, seluruh `laporan/` (termasuk `paket_uji_penguji_ad_v95r/` & snipet DOCX), `research_synthetic_sandbox/`, `.env.example`, serta skrip `backup_remote_pocc.sh` (tanpa rahasia, tanpa `secrets/`, tanpa `.env`, tanpa `.pgpass`, tanpa dump DB mentah).

## 1. Melengkapi Dump Produksi `pocc` (Saat VPN / SSH ke `10.20.229.43` Aktif)

Jalankan skrip terlampir `backup_remote_pocc.sh` di host `bmkg@precursor` (`10.20.229.43`):

```bash
chmod 600 "$HOME/.pgpass"
chmod +x backup_remote_pocc.sh
./backup_remote_pocc.sh
```

Skrip tersebut akan menjalankan (dengan `set -euo pipefail`, `export PGPASSFILE="$HOME/.pgpass"`, `psql -v ON_ERROR_STOP=1`, dan `trap ... EXIT` cleanup):
1. Verifikasi read-only guardrail:
   - `case_analysis_engine.py:18`: `M0_QUORUM_THRESHOLD = 4` (`quorum >= 4`)
   - `spatiotemporal_coherence.py:25`: `M0_QUORUM_THRESHOLD = 4`
   - `/opt/pimes/laws/runtime/notification_dispatcher.py:48`: `payload = {"chat_id": channel_id, "text": tg_text, "parse_mode": "HTML"}`
   - `public.warnings`: `WRN_HIST_20260901_0901001 = 0` baris
2. `pg_dump --format=custom --no-owner --no-acl` terhadap `pocc` (PostgreSQL `16.16`) untuk:
   - `public.warning_ground_truth_matches`
   - `public.bmkg_earthquakes`
   - `public.events`
   - `public.warnings`
   - `public.case_analysis`
   - `public.geomagnetic_space_weather_daily` (schema-only, `--schema-only`, 0 baris)
3. Pengemasan `/opt/pimes` remote (minus cache/venv/secret/data mentah), enkripsi AES-256-CBC PBKDF2 (`openssl enc`), dan penulisan `SHA256SUMS.txt`.

## 2. Dekripsi & Verifikasi Integritas Arsip

```bash
sha256sum -c SHA256SUMS.txt
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 \
  -pass file:passphrase_<TIMESTAMP>.key \
  -in pimes_v95r_full_restore_<TIMESTAMP>.tar.gz.enc \
  -out pimes_v95r_full_restore_<TIMESTAMP>.tar.gz
tar -tzf pimes_v95r_full_restore_<TIMESTAMP>.tar.gz | head -n 40
```

## 3. Langkah Restore ke Engine / Host Baru (PostgreSQL 16.16)

1. Pasang PostgreSQL `16.16` dan buat basis data kosong `pocc`:
   ```bash
   createdb -U postgres pocc
   ```
2. Pulihkan dump custom format (dry-run terlebih dahulu dengan `--list`):
   ```bash
   pg_restore --list pocc_core_tables.dump | head -n 40
   pg_restore --no-owner --no-acl --exit-on-error -d pocc pocc_core_tables.dump
   pg_restore --no-owner --no-acl --schema-only --exit-on-error -d pocc pocc_geomag_schema.dump
   ```
3. Ekstrak arsip kode ke `/opt/pimes`, buat Python virtual environment baru, salin `.env.example` → `.env` (`chmod 600 .env`), isi kredensial baru di luar Git.
4. Uji *dry-run* dan pastikan guardrail tetap utuh:
   - `M0_QUORUM_THRESHOLD = 4` (`quorum >= 4`) pada `case_analysis_engine.py:18` dan `spatiotemporal_coherence.py:25`
   - Baris 48 `/opt/pimes/laws/runtime/notification_dispatcher.py`: `payload = {"chat_id": channel_id, "text": tg_text, "parse_mode": "HTML"}`
   - `SELECT count(*) FROM public.warnings WHERE warning_id = 'WRN_HIST_20260901_0901001';` harus `0`.

## 4. Daftar Item Terbuka (`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`)

- Eksekusi live `pg_dump` & pengemasan `/opt/pimes` remote (tertahan karena SSH `10.20.229.43:22` *timed out* / VPN belum aktif).
- Uji *dry-run restore* pada instance PostgreSQL `16.16` terisolasi.
- Deduplikasi baris `PENDING`/`UNMATCHED` pada `public.warning_ground_truth_matches`.
- Penerapan `UNIQUE NULLS NOT DISTINCT` atau indeks unik parsial `WHERE bmkg_event_id IS NULL`.
- Aktivasi *ingest* `public.geomagnetic_space_weather_daily` (0 baris) dan arsip *waveform* 1 Hz sebelum mencabut fallback statis `(2.7, -12.0)`.
- Perbaikan writer `events.peak_probability` (6 baris `0.0` pada `b1b078` & `d3750a`).
- Evaluasi TSTR & kalibrasi probabilitas pada *holdout* riil terkalibrasi.
