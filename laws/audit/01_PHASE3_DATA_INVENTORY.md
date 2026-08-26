# 01 PHASE3 DATA INVENTORY

FINAL DATA GATE: **BLOCKED**

## RAW ULF

- Search root: `D:\multi\scalogramv3`
- Candidate files inspected: 13118
- Initial compatible hits: 3
- Manual false-positive review: 3/3 rejected
- Verified compatible raw H/D/Z time series: 0
- Inventory CSV: `d:\opt\pimes\laws\PHASE3_RAW_ULF_INVENTORY.csv`

Rejected hits:

1. `magbind\MODULE_REGISTRY.csv` — module registry text, not data.
2. `pull\tersetruktur.txt` — dissertation audit notes, not data.
3. `.venv\Lib\site-packages\reportlab\fonts\DarkGarden-readme.txt` — font readme, not data.

## Earthquake catalog

- File: `D:\multi\scalogramv3\magnitu_s0_catalog_declustered.csv`
- Rows: 3630
- Period: 2022-01-01 to 2025-08-30
- Duplicate event IDs: 0

Magnitude counts per year:

```json
{
  "2022": {
    "M>=5.0": 89,
    "M>=5.5": 18,
    "M>=6.0": 6
  },
  "2023": {
    "M>=5.0": 104,
    "M>=5.5": 26,
    "M>=6.0": 13
  },
  "2024": {
    "M>=5.0": 75,
    "M>=5.5": 14,
    "M>=6.0": 4
  },
  "2025": {
    "M>=5.0": 47,
    "M>=5.5": 16,
    "M>=6.0": 5
  }
}
```

## Space weather

- Kp: observed 3-hour, 2018-01-01 to 2026-06-10, 3083 unique days, 0 missing days estimated.
- Dst: observed daily, 2018-01-01 to 2024-12-31, 2557 unique days, 0 missing days estimated.

## Temporal overlap

- ULF ∩ Catalog ∩ Kp ∩ Dst usable days: 0
- Cause: raw ULF H/D/Z unavailable/unverified.

## Provenance and leakage

- Preprocessing provenance: FAIL
- Leakage gate: FAIL DATA GATE
- Replay: NOT RUN
- Training: NOT RUN
- Synthetic/proxy: NOT USED
