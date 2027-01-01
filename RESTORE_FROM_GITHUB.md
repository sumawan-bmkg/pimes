# RESTORE FROM GITHUB (ENCRYPTED) — PIMES V9.5-R

Branch ini menyimpan **bundel backup penuh terenkripsi AES-256-CBC PBKDF2 (`200.000` iterasi)** untuk pemulihan ke engine/host lain.

> **Keamanan:** Berkas kunci (`pimes_v95r_20270101T081945Z.keyfile`) **TIDAK** disimpan di GitHub. Simpan dan bawa kunci tersebut secara terpisah/offline dari lokasi `D:\backup_pimes_v95r_keys\pimes_v95r_20270101T081945Z.keyfile`.

## Langkah Restore di Engine / Host Baru
```bash
# 1. Clone branch backup terenkripsi
git clone --single-branch --branch backup/encrypted-v95r-20270101T081945Z https://github.com/sumawan-bmkg/pimes.git
cd pimes

# 2. Gabungkan bagian arsip terenkripsi & verifikasi SHA-256
cat pimes_v95r_full_restore_20270101T081945Z.tar.gz.enc.part* > pimes_v95r_full_restore_20270101T081945Z.tar.gz.enc
echo "a3f906ef39e48914f5dbdb0b5c35bb9fdf13e10654c7666c8431fb6274c40f9c  pimes_v95r_full_restore_20270101T081945Z.tar.gz.enc" | sha256sum -c -

# 3. Dekripsi menggunakan keyfile yang disimpan terpisah
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 \
  -pass file:/path/to/pimes_v95r_20270101T081945Z.keyfile \
  -in pimes_v95r_full_restore_20270101T081945Z.tar.gz.enc \
  -out pimes_v95r_full_restore_20270101T081945Z.tar.gz

# 4. Ekstrak & verifikasi seluruh isi bundel
tar -xzf pimes_v95r_full_restore_20270101T081945Z.tar.gz
cd pimes_v95r_full_restore_20270101T081945Z
sha256sum -c SHA256SUMS.txt

# 5. Ikuti RESTORE_RUNBOOK.md untuk pg_restore ke PostgreSQL 16.16 (pocc)
```

## Isi Bundel Terenkripsi
- `db/pocc_full_no_owner_acl.dump` (`53.208.742` B)
- `db/pocc_priority_tables.dump` (`1.057.614` B)
- `db/pocc_schema_only.sql` (`116.308` B)
- `db/pocc_row_counts.json` (`510` B)
- `local_workspace/d_opt_pimes_local_portable.tar.gz` (`.gitignore`, `laporan/`, `research_synthetic_sandbox/`, `web/`, `core/`)
- `.env.example`, `RESTORE_RUNBOOK.md`, `SHA256SUMS.txt`, `MANIFEST_BACKUP_FULL.json`

## Catatan Guardrail (`[FAKTA TERVERIFIKASI]`)
- `M0_QUORUM_THRESHOLD = 4` (`case_analysis_engine.py:18`, `spatiotemporal_coherence.py:25`)
- `notification_dispatcher.py:48` tetap `parse_mode: "HTML"`
- `WRN_HIST_20260901_0901001 = 0`
