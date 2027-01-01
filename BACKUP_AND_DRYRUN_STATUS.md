# Status Backup Penuh & Verifikasi Dry-Run Restore — PIMES V9.5-R

**Tanggal Verifikasi (UTC):** `2027-01-01T08:54:12Z`  
**Repositori:** `https://github.com/sumawan-bmkg/pimes.git`

## 1. Branch & Artefak Arsip di GitHub (`[FAKTA TERVERIFIKASI]`)
- **`main`** — Eviden Bab IV, diagram 300 DPI/SVG/PDF, snipet DOCX, `research_synthetic_sandbox/`, `.gitignore`, `.env.example`, `config/runtime.yaml.example`, `scripts/restore_secrets_template_check.py` (validator cutover 62 berkas karantina tanpa mencetak secret), `large_assets_meta/` (inventaris SHA-256 aset besar: `opt_pimes_remote_code.tar.zst` `460M`, `90` berkas bobot model [60 ter-hash], `/opt/pimes/venv` `5.0G`, rencana transfer `/opt/pimes/data` `170G`), dan `system_files/` (kode `/opt/pimes` tersanitasi + `35` unit `systemd`).
- **`backup/encrypted-v95r-20270101T081945Z`** (`6abb68b2043c0da30830363b10e6ad8a86464174`) — Bundel backup penuh terenkripsi AES-256-CBC PBKDF2 (`200.000` iterasi, 2 bagian ≤30 MiB, SHA-256 gabungan: `a3f906ef39e48914f5dbdb0b5c35bb9fdf13e10654c7666c8431fb6274c40f9c`). *Keyfile* disimpan terpisah/offline di `D:\backup_pimes_v95r_keys\pimes_v95r_20270101T081945Z.keyfile`.

## 2. Verifikasi *Dry-Run Restore* PostgreSQL `16.16` & Integritas (`[FAKTA TERVERIFIKASI]`)
- `pg_restore --list`: exit code **`0`** (`353` baris TOC: `38` tabel, `38` data tabel, `16` view).
- *Dry-run restore* ke cluster PostgreSQL `16.16` *ephemeral* (port `55432`): exit code **`0`**, durasi **`15` detik**, paritas `100%` pada semua tabel utama.
- `OUTER_MISMATCHES = 0`, `BUNDLE_MISMATCHES = 0`, paket uji A–D `3bcacbe67dbe0231380ff0a9870eda7dfca0565cfa006aa47843b16310c75e3e`, sandbox `5671caac91e2896795ee65b0610edb5956209ab4355c84c7d51caff09fe4d659`.

## 3. Guardrail Produksi (`[FAKTA TERVERIFIKASI]`)
- `M0_QUORUM_THRESHOLD = 4` (`case_analysis_engine.py:18`, `spatiotemporal_coherence.py:25`)
- `notification_dispatcher.py:48`: `payload = {"chat_id": channel_id, "text": tg_text, "parse_mode": "HTML"}`
- `warnings = 81`, `WRN_HIST_20260901_0901001 = 0`, DB produksi port `5432` tidak tersentuh.

## 4. Item Terbuka (`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`)
- **`[TEMUAN/ANOMALI]`** `warning_ground_truth_matches` terus bertambah akibat kebocoran `NULL != NULL` (`36.021` → **`36.032`**), `geomagnetic_space_weather_daily = 0` baris (fallback statis `(2.7, -12.0)` masih di `laws_stlaf_production_runner.py:89–91`), dan `waveform_1hz_tables = 0`.
- Transfer off-host aset biner besar (`opt_pimes_remote_code.tar.zst` `460M`, `90` berkas bobot model, `/opt/pimes/venv` `5.0G`, `/opt/pimes/data` `170G`) saat bandwidth LAN/off-peak (perintah `rsync`/`scp` tersedia di `large_assets_meta/data_170g_transfer_plan.txt`).
- Pengisian ulang aman `62` berkas sensitif di `system_files/EXCLUDED_BY_SECRET_SCAN.txt` (validasi dengan `python3 scripts/restore_secrets_template_check.py`).
- Penyimpanan *keyfile* dekripsi di brankas/*offline* terpisah dari arsip `.enc`.
- Deduplikasi terkendali `PENDING`/`UNMATCHED` + `UNIQUE NULLS NOT DISTINCT` / indeks parsial `WHERE bmkg_event_id IS NULL` (PostgreSQL `16.16`), aktivasi *ingest* cuaca antariksa & *waveform* 1 Hz, serta evaluasi TSTR *holdout* riil.
