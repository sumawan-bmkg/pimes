## Sinkronisasi Eviden Tambahan — PIMES V9.5-R (2026-12-30, Draf Siap Tempel)

> *Draf ini tidak menimpa `d:\opt\pimes\laporan\MANIFES_EVIDEN_DISERTASI.md` secara otomatis.*

### Hash Manifes & Laporan Terverifikasi (`[FAKTA TERVERIFIKASI]`)
- Paket Bab IV (`MANIFES_PAKET_BAB4_V95R.md`): `01281326b88739ebe1d1d7cd7996a7db62f5faea0bacfcdfde536de212106eec`
- Revisi Bab IV (`04_revisi_bab4_pimes_v95r_dan_rencana_migrasi.md`): `061c7f07ba361a2df7fd8c9863e880d28add19351d2951d27dfd49dffba36c51`
- Rekonsiliasi P0–P2 (`05_rekonsiliasi_loco_dan_pre_migration_p0_p2.md`): `50a0ce200dfb9c1d01aa07b264b88c8aca8c4234e12a5acaf0674811da9e6aaf`
- Paket Uji A–D (`MANIFES_UJI_PENGUJI_AD.md`): `3bcacbe67dbe0231380ff0a9870eda7dfca0565cfa006aa47843b16310c75e3e`
- Sandbox Sintetis baseline: `5fe8b2b87954eef1e531dfe0a6e8bf627414ecf305ea96c3e1eb3a47a27c0bae`
- Sandbox Sintetis pasca-kalibrasi COI/ECE (`MANIFES_SANDBOX_SINTETIS.md`): `5671caac91e2896795ee65b0610edb5956209ab4355c84c7d51caff09fe4d659`

### Item Pasca-Sidang (`[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`)
- [ ] `pg_dump -Fc` + SHA-256 `public.warning_ground_truth_matches`.
- [ ] Deduplikasi terkendali `PENDING`/`UNMATCHED` dan pemasangan `UNIQUE NULLS NOT DISTINCT` / indeks parsial `WHERE bmkg_event_id IS NULL` (PostgreSQL `16.16`).
- [ ] Ingest `public.geomagnetic_space_weather_daily` (0 baris) dan arsip *waveform* 1 Hz.
- [ ] Perbaikan writer `events.peak_probability` (6 baris `0.0` pada `b1b078` & `d3750a`).
- [ ] Evaluasi TSTR & kalibrasi probabilitas pada *holdout* riil terkalibrasi.
