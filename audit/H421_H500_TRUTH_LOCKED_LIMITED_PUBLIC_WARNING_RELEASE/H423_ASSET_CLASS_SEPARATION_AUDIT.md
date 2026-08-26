# H423 — ASSET CLASS SEPARATION AUDIT
================================================================================
1. Physical Production Assets: Exactly 24 verified canonical stations in `config/stations_operational_24.csv`.
2. Planned Future Assets: Stored strictly in non-production roadmap design artifacts.
3. Separation Enforcement: Hard admission filter in `pimes-ingest` rejects any packet with station_code not in 24-station whitelist.
