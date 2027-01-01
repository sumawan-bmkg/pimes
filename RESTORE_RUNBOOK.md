# RESTORE RUNBOOK — PIMES V9.5-R (Portable Full Restore)

**Backup ID:** `pimes_v95r_full_restore_20270101T081945Z`  
**Source Host:** `bmkg@precursor` (`10.20.229.43`), PostgreSQL `16.16`, DB `pocc` (READ-ONLY)

> **PERINGATAN:** Bundel ini berisi dump basis data `pocc`. **DILARANG** diunggah ke GitHub. Simpan file `.tar.gz.enc` dan berkas kunci (`D:\backup_pimes_v95r_keys\`) secara terpisah.

## 1. Dekripsi & Verifikasi Integritas
```bash
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 \
  -pass file:/path/to/pimes_v95r_20270101T081945Z.keyfile \
  -in pimes_v95r_full_restore_20270101T081945Z.tar.gz.enc \
  -out pimes_v95r_full_restore_20270101T081945Z.tar.gz

tar -xzf pimes_v95r_full_restore_20270101T081945Z.tar.gz
cd pimes_v95r_full_restore_20270101T081945Z
sha256sum -c SHA256SUMS.txt
```

## 2. Restore PostgreSQL 16.16 (`pocc`)
```bash
export PGPASSFILE="C:\Users\Admin/.pgpass"
chmod 600 ""
createdb -h 127.0.0.1 -U bmkg pocc
pg_restore -h 127.0.0.1 -U bmkg -d pocc --no-owner --no-acl --clean --if-exists db/pocc_full_no_owner_acl.dump
```
*(Alternatif tabel prioritas saja: `db/pocc_priority_tables.dump`.)*

## 3. Unduh Arsip Kode Remote `opt_pimes_remote_code.tar.zst` (460M)
```bash
scp bmkg:/tmp/pimes_backup_dl_20270101T081945Z/opt_pimes_remote_code.tar.zst ./remote_code/
echo "92f1f84e62eaf2fcdb64aa62cb1b16f94c82de31c20bf589b889160f02a51174  remote_code/opt_pimes_remote_code.tar.zst" | sha256sum -c -
```

## 4. Verifikasi Guardrail Wajib Pasca-Restore (`[FAKTA TERVERIFIKASI]`)
- Baris ke-48 `/opt/pimes/laws/runtime/notification_dispatcher.py`: `payload = {"chat_id": channel_id, "text": tg_text, "parse_mode": "HTML"}`
- `M0_QUORUM_THRESHOLD = 4` di `case_analysis_engine.py:18` & `spatiotemporal_coherence.py:25`
- `WRN_HIST_20260901_0901001` pada `public.warnings` = `0`

## 5. Item Terbuka (`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`)
- Dry-run restore `pocc_full_no_owner_acl.dump` ke instance PostgreSQL 16.16 uji terpisah.
- Unduhan 460M `opt_pimes_remote_code.tar.zst` (ditunda karena bandwidth VPN ~100 KB/s).
- Deduplikasi `PENDING` (`16.738`) / `UNMATCHED` (`19.154`) & `UNIQUE NULLS NOT DISTINCT` / indeks parsial `WHERE bmkg_event_id IS NULL`.
- Aktivasi *ingest* `public.geomagnetic_space_weather_daily` (`0` baris) & arsip *waveform* 1 Hz sebelum mencabut fallback statis `(2.7, -12.0)`.
- Evaluasi TSTR & kalibrasi probabilitas pada *holdout* riil terkalibrasi.
