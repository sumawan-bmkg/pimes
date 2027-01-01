# RDMC Analysis

## Critical Finding

**The SFTP server at 202.90.198.224:4343 is NOT the PIMES data source.**

All 22 BMKG stations configured in PIMES (ALR, AMB, CLP, GTO, KPY, LPS, LUT, LWA, LWK, MLB, PLU, ROT, SBG, SCN, SKB, SMI, SRG, SRO, TNT, TRD, TRT, YOG) have **empty folders** on this server.

## Server Data Model Summary

| Metric | Value |
|--------|-------|
| Total station folders | 39 |
| Folders with data | 3 (BYN, DNP, PLR/JYP have year dirs) |
| Folders with PIMES data | 0 |
| Total files | 122 |
| Total size | 655.30 MB |
| Latency | 0.825s |

## Files Found (Non-PIMES)

| Station | Files | Size | Format | Date Range |
|---------|-------|------|--------|------------|
| BYN | 45 | 262 MB | `BYN_YYYYMMDD.txt` | Aug-Oct 2018 |
| DNP | 74 | 394 MB | `YYYYMMDDHHmmss.lem` | 2018-2019 |
| PLR | ~3 | - | `indigo_YYYYMMDD.dat` | 2015-2016 |
| JYP | ~3 | - | `lemi_YYYYMMDD.txt` | 2015-2016 |

## PIMES Station Folders (ALL EMPTY)

ALR, AMB, BTN, CLP, GSI, GTO, KPG, KPY, KINDEX, LPS, LUT, LWA, LWK, MJB, MLB, PLU, SBG, SCN, SKB, SKM, SMG, SMI, SRG, SRO, TND

## Conclusion

The `collector.yaml` SSH server (`202.90.198.224:4343`) hosts **precursor instrument data**, not BMKG magnetometer data. The actual BMKG magnetometer data (SYYMMDD.STATION format) that PIMES consumes comes from either:

1. **FTP server**: `ftp.bmkg.go.id` (port 21, anonymous)
2. **Different SFTP path** not yet discovered
3. **Different server** not yet configured

## Implications

- **v5 Burn-in**: All SFTP downloads fail because no PIMES data exists on this server
- **PDAC**: Cannot certify data acquisition without the correct data source
- **RemoteDataLocator (RDL)**: Must be built for the correct server, not this one
- **Architecture decision needed**: Which server/path provides the SYYMMDD.STATION data?

## Next Steps

1. Test FTP connection to `ftp.bmkg.go.id` from Ubuntu
2. Verify if production data is on FTP
3. Build RDL for whichever server has the PIMES data
4. Re-run RDMC + PDAC on correct server
