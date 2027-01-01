# Manifes Paket Eviden Disertasi Bab IV — PIMES V9.5-R

**Tanggal Penyusunan:** `2026-12-30` (berdasarkan audit *read-only* `2026-12-29T23:36Z` & konfirmasi `2026-12-29T23:39Z` di `bmkg@precursor`, `PostgreSQL 16.16`, DB `pocc`)  
**Guardrail:** `M0_QUORUM_THRESHOLD = 4`, `notification_dispatcher.py:48` `parse_mode: "HTML"`, `WRN_HIST_20260901_0901001 = 0`.

## Daftar Artefak Baru dalam Paket Ini (`[FAKTA TERVERIFIKASI]`)

| Berkas Relatif | Ukuran (Byte) | SHA-256 |
|---|---:|---|
| `gambar/bab4_korelasi_loco_dan_stratifikasi_wgtm.png` | `603297` | `71c10c4175347cffe0644646b44e9fb1ff8a9f0dc52f72f2454573d87ea682be` |
| `gambar/bab4_arsitektur_crnn_kuorum_dan_normalisasi_kp_dst.png` | `588915` | `55f212a75bec2b68f39319d94242ae2b7f9f7171b3ca26cfcc63928f62afaf42` |
| `tabel/bab4_ringkasan_korelasi_loco.csv` | `1993` | `01770da739da795bc0986325f33d4ca0645f4a265ff4d7d4fd6a23f0353e688e` |
| `tabel/bab4_ringkasan_eviden_v95r.json` | `7231` | `1bcf66ac2134e1b3f1242cd5b303576416b33c929e8e5795d54b153fdbaa21ed` |

## Referensi Dokumen Narasi Disertasi Terkait (`[FAKTA TERVERIFIKASI]`)

- `../narasi_disertasi/03_audit_korelasi_magnitudo_azimuth_dan_duplikasi_wgtm.md` (`11.276` byte, SHA-256: `cd548fd6fe67a58c04e6c79a318c9831e9f75d3d4796efb151d1001b57403052`)
- `../narasi_disertasi/04_revisi_bab4_pimes_v95r_dan_rencana_migrasi.md` (`14.060` byte, SHA-256: `061c7f07ba361a2df7fd8c9863e880d28add19351d2951d27dfd49dffba36c51`)
- `../narasi_disertasi/05_rekonsiliasi_loco_dan_pre_migration_p0_p2.md` (`6.895` byte, SHA-256: `50a0ce200dfb9c1d01aa07b264b88c8aca8c4234e12a5acaf0674811da9e6aaf`)

## Item yang Ditandai `[BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL]`

- Eksekusi `pg_dump` + SHA-256 `public.warning_ground_truth_matches` sebelum perubahan skema.
- Deduplikasi terkendali baris `PENDING` (`16.738`) dan `UNMATCHED` (`17.900`) setelah arsip read-only.
- Penerapan `UNIQUE NULLS NOT DISTINCT (warning_id, bmkg_event_id)` atau indeks parsial `WHERE bmkg_event_id IS NULL` (PostgreSQL `16.16`).
- Pengaktifan pipeline ingest cuaca antariksa untuk mengisi `public.geomagnetic_space_weather_daily` (saat ini `0` baris) sebelum menghapus fallback statis `(2.7, -12.0)`.
- Pembaruan akhir `d:\opt\pimes\laporan\MANIFES_EVIDEN_DISERTASI.md` (menambahkan hash `061c7f07...`, `50a0ce20...`, dan paket ini).
