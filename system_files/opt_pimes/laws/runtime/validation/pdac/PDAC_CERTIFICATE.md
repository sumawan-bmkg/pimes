# PDAC CERTIFICATE

**PDAC UUID:** 314809e9-0d87-4773-a394-e176fbbba6d4
**Generated:** 2026-07-15T01:49:56.601927+00:00

| Check | Result |
|-------|--------|
| SFTP Connected | PASS |
| Downloaded > 0 | FAIL |
| All Stations | FAIL |
| Freshness OK | FAIL |
| Archive Complete | FAIL |
| Failure Recovery | PASS |
| Traceability Chain | FAIL |

**Score:** 2/7
**Verdict:** FAIL

## Issues

- **No files downloaded**. The remote server has no matching data for the configured date.
  This is expected when the BMKG server has not yet published the latest data.
  PDAC will PASS once the collector successfully downloads data.

## Recommendation

Verify BMKG server data availability. Run PDAC again when data is published.

## Evidence Files

- COLLECTOR_DISCOVERY.json
- COLLECTOR_FAILURE_REPORT.md
- COLLECTOR_PERFORMANCE.md
- DATA_FRESHNESS_REPORT.md
- PDAC_CERTIFICATE.md
- TRACEABILITY_GRAPH.json
- archive_manifest.json
- collector_evidence.json
- collector_manifest.json
- collector_performance.json
- data_freshness.json
- download_manifest.json
- failure_injection.json
- reader_traceability.json
- remote_inventory.json
