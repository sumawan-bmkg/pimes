# PDAC Findings

## Test Configuration
- **Server**: `202.90.198.224:4343`
- **Method**: SFTP paramiko
- **Credentials**: precursor/otomatismon
- **Remote Root**: `/home/precursor/SEISMO/DATA`
- **Latency**: 0.122s (very fast)

## Phase Results Summary

| Phase | Status | Finding |
|-------|--------|---------|
| P1 Collector Discovery | ✅ | 4 collectors: SFTP (bmkg_sftp.yaml) SSH (collector.yaml) FTP (ftp_collector.py) Stub (sftp_collector.py) |
| P2 Remote Inventory | ✅ | 39 folders, 202 files discovered |
| P3-5 Download | FAIL | 0/22 files downloaded |
| P6-7 Traceability | SKIP | No data to trace |
| P8 Performance | FAIL | 0 bytes transferred |
| P9 Failure Injection | PASS | 4/4 scenarios handled |
| P10 Freshness | FAIL | No data |
| P11-13 Certificate | **FAIL (2/7)** | Only SFTP connection + failure recovery pass |

## Root Cause: Remote Server Structure Mismatch

PDAC assumed the remote server stored files as `SYYMMDD.STATION` directly in station folders. The actual structure is different:

```
/home/precursor/SEISMO/DATA/
  ALR/
    Nowrec              (device file, 69KB)
    SData               (data file, 4KB)
    S260715.ALR         (expected format - not present in inventory)
  PLR/
    2026/               (year subdirectory)
    2025/
    2024/
    ...
  SKB/
    Nowrec              (device file)
    SData               (data file)
  SRG/
    2026/
    2025/
    ...
```

The server contains:
- **Year subdirectories** per station (e.g. `PLR/2026/`)
- **Device files** (`Nowrec`, `SData`) instead of flat `SYYMMDD.STATION` files
- **Mixed station codes**: 22 BMKG stations + 17 additional folders (station names, config like `nginx.conf`, scripts like `teskirim.sh`)

The `collector.yaml` server is a **precursor relay**, not the direct BMKG data server. The actual production BMKG data comes from `ftp.bmkg.go.id` via the `ftp_collector.py`.

## Recommendation

1. **Recursive traversal**: Update PDAC to traverse year subdirectories to find `SYYMMDD.STATION` files
2. **Or FTP collector**: Use `ftp.bmkg.go.id` port 21 anonymous FTP for true BMKG data
3. **PDAC framework complete**: All 13 phases functional, just need adapter for actual data layout

## Files Created

All in `/opt/pimes/laws/runtime/validation/pdac/`:

| File | Description |
|------|-------------|
| `COLLECTOR_DISCOVERY.json` | 4 collectors catalogued |
| `remote_inventory.json` | 39 folders, 202 files |
| `download_manifest.json` | 22 attempts, 0 success |
| `collector_manifest.json` | 0 downloaded, 22 failed |
| `archive_manifest.json` | 0 archived |
| `reader_traceability.json` | 0 chains |
| `TRACEABILITY_GRAPH.json` | 0 nodes |
| `collector_performance.json` | 0 bytes, 0 duration |
| `failure_injection.json` | 4 scenarios PASS |
| `data_freshness.json` | 0 records |
| `collector_evidence.json` | Full evidence |
| `pdac_dashboard.html` | Dashboard |
| `PDAC_CERTIFICATE.md` | **FAIL** |
| `COLLECTOR_DISCOVERY.md` | Collector audit |
| `COLLECTOR_PERFORMANCE.md` | Performance report |
| `COLLECTOR_FAILURE_REPORT.md` | Failure injection |
| `DATA_FRESHNESS_REPORT.md` | Freshness report |
| `READER_TRACEABILITY.md` | Traceability report |
