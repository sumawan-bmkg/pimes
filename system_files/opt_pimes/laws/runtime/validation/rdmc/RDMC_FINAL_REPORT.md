# Remote Data Certification (RDC) — Layer-0 Architecture

## RDMC v2.1 Final Results

**Catalogs:**
- Deep catalog: ~400k+ entries
- File signatures: 22+ stations
- Instrument matrix: 21 PIMES + 18 other = 39 total
- Directory grammar: 22 PIMES stations
- Data completeness: 20 stations with year maps

## Key Findings

1. **All 22 PIMES stations have data** — ALR (4,210 files) through YOG (109,713 files)
2. **Massive stations**: YOG (109,713), LWA (86,523), MLB (81,200), KPY (41,483)
3. **Nowrec/ directory**: Contains 40,827 items — likely live streaming data
4. **Format IAGA/ directory**: Standard IAGA-2002 format detected
5. **Vendor directories**: LEMI, Indigo instrument vendors identified
6. **Historical archive**: Years range from 1603 (2016) to 2403 in variety of formats

## Architecture Decision

RDMC is no longer a utility. It is **Layer-0** of PIMES architecture:

```
Layer 0:  RDMC (Remote Data Model Certification)
             ├── Scanner
             ├── Signatures
             ├── Grammar
             ├── Classification
             ├── Freshness
             └── Lineage
Layer 1:  Collector (Contract-based, reads RDC outputs)
Layer 2:  Repository (Raw data archive)
Layer 3:  RuntimeKernel (Pipeline, inference, fusion)
Layer 4:  Application (Dashboard, alerts, storage)
```

## Files
- `/opt/pimes/laws/runtime/validation/rdmc/rdmc.log` — Full run log
- `/opt/pimes/laws/runtime/validation/rdmc/DEEP_CATALOG.json` — Full catalog
- `/opt/pimes/laws/runtime/validation/rdmc/FILE_SIGNATURES.json` — Signatures
- `/opt/pimes/laws/runtime/validation/rdmc/INSTRUMENT_MATRIX.json` — Classification
- `/opt/pimes/laws/runtime/validation/rdmc/DIRECTORY_GRAMMAR.json` — Grammar
- `/opt/pimes/laws/runtime/validation/rdmc/DATA_COMPLETENESS.json` — Completeness
- `/opt/pimes/laws/runtime/validation/rdmc/artifacts/*.json` — Per-station sigs
