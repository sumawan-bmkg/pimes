# PROSPECTIVE DECISION LEDGER & HASH CHAIN SPECIFICATION
================================================================================
Setiap inferensi direkam secara immutable ke dalam SQLite WAL database sebelum katalog gempa diproses.

### HASH CHAIN FORMULA:
```
HASH(n) = SHA256( HASH(n-1) + canonical_payload_json(n) )
```
Payload kanonik memuat: `decision_id`, `decision_time_utc`, `data_cutoff_utc`, `model_hash`, `active_station_mask`, `d_active_km`, `probability`, `threshold`.

Aturan Kritis: Waktu cutoff data $\le$ waktu keputusan ($	ext{Lookahead} = 0	ext{ detik}$).
