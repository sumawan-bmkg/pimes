# RESTORE PROFILES v1.0 / v2.0 (ENCRYPTED) — PIMES V9.5-R

Cabang ini menyimpan **bundel terenkripsi AES-256-CBC PBKDF2 (`200.000` iterasi)** berisi profil rilis `v1.0` (`peak_threshold: 0.75`), `v2.0` (`peak_threshold: 0.60`), `README.md`, `docs/EVIDENCE_INDEX.md`, dan `laporan/MANIFES_EVIDEN_DISERTASI.md`.

> Cabang `backup/encrypted-v95r-20270101T081945Z` tetap utuh dan tidak ditimpa. *Keyfile* (`D:\backup_pimes_v95r_keys\pimes_v1_v2_20270101.keyfile`) disimpan terpisah/offline di luar GitHub.

```bash
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 \
  -pass file:/path/to/pimes_v1_v2_20270101.keyfile \
  -in pimes_v1_v2_profiles_20270101.tar.gz.enc \
  -out pimes_v1_v2_profiles_20270101.tar.gz
tar -xzf pimes_v1_v2_profiles_20270101.tar.gz
cd v1_v2_profiles_20270101 && sha256sum -c SHA256SUMS.txt
```