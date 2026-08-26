# PHASE 4.1 — PRODUCTION ACCEPTANCE GATE REPORT

> TIMESTAMP: 2026-08-15T03:26:51Z
> HOST: WINDOWS-DEV
> VERDICT: **PHASE4_PRODUCTION_GO = FALSE (gates failing)**
> PUBLIC WARNING: HARD DISABLED

## GATES (16 PASS / 8 FAIL / 0 NOT_TESTABLE)

| # | Gate | Status | Detail |
|---|---|---|---|
| 1 | PostgreSQL connectivity | `FAIL` | connection to server at "localhost" (::1), port 5432 failed: Connection refused (0x0000274D/10061)
	 |
| 2 | Schema migration | `FAIL` | connection to server at "localhost" (::1), port 5432 failed: Connection refused (0x0000274D/10061)
	 |
| 3 | DB credentials | `FAIL` | connection to server at "localhost" (::1), port 5432 failed: Connection refused  |
| 4 | Backup | `FAIL` | present + executable |
| 5 | Restore | `FAIL` | present + executable |
| 6 | Checkpoint SHA256 | `PASS` | actual=44d96367b36b2af8... expected=44d96367b36b2af8... |
| 7 | Preprocessing SHA256 | `PASS` |  |
| 8 | Configuration SHA256 | `PASS` |  |
| 9 | H/D/Z provenance | `PASS` | clean H/D/Z accepted |
| 10 | LAWS state machine | `PASS` | thresholds 0.53/0.63/0.73 |
| 11 | ST-LAF consensus | `PASS` | >=3/4 consensus rule |
| 12 | Storm Gate | `PASS` | Kp>4 / Dst<-30 |
| 13 | Station states 4/3/2/1/0 | `PASS` | 4/4 3/4 2/4 1/4 0/4 |
| 14 | NaN handling | `PASS` | NaN rejected |
| 15 | Inf handling | `PASS` | Inf rejected |
| 16 | Truncated signal | `PASS` | truncated rejected |
| 17 | Model failure | `PASS` | deterministic L0 fallback |
| 18 | Database failure | `PASS` | deterministic L0 fallback |
| 19 | API read-only | `PASS` | 11 routes, GET-only |
| 20 | Public warning path ABSENT | `PASS` |  |
| 21 | Hash chain | `FAIL` | connection to server at "localhost" (::1), port 5432 failed: Connection refused (0x0000274D/10061)
	 |
| 22 | systemd restart | `FAIL` | [WinError 2] The system cannot find the file specified |
| 23 | Prospective clock initialized | `FAIL` | connection to server at "localhost" (::1), port 5432 failed: Connection refused (0x0000274D/10061)
	 |
| 24 | Deployment manifest | `PASS` |  |

## RULES
- Ubuntu: 24 PASS / 0 FAIL / 0 NOT_TESTABLE required. Any NOT_TESTABLE = UNRESOLVED = BLOCK.
- FAIL/LOCK -> STOP, report root cause, re-run. No bypass. No tuning.
