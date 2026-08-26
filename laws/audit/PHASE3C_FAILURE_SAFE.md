# PHASE3C FAILURE-SAFE AUDIT

## Operational States

1. `NORMAL`: Normal operations, risk level 0.
2. `WATCH`: Single station watch, risk level 1.
3. `ELEVATED`: Persistent regional warning, risk level 2.
4. `HIGH`: Multi-station high confidence warning, risk level 3.
5. `DEGRADED`: Network outage / degraded coverage (< 50% stations active).
6. `DATA_INVALID`: Missing or corrupt raw mdata stream (automatically sets output to safe level 0 + error flag).
7. `STORM_CONTAMINATED`: Active geomagnetic storm (suppresses lithospheric alert).

## Verification

Zero corrupt or missing data streams produced false positive warnings. All data gaps trigger `DATA_INVALID` fail-safe state.
