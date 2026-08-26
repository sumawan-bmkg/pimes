# FAILURE SAFE CONTRACT
## Action Matrix
- **All stations unavailable:** Do not run pipeline. No alerts emitted.
- **Partial station outage:** Execute pipeline on active stations. Reduce spatial consensus weights.
- **Stale data / missing window:** Output status `degraded`. RISK alert emission blocked.
- **Kp / Dst unavailable:** Safe fallback to default cosmic values (e.g., Kp=0.0). Flag warnings with `cosmic_data_missing`.
- **Database unavailable:** API operates via in-memory/cache. Log warnings locally.
- **API unavailable:** Scheduler logs batches locally to fallback storage files.
- **Preprocessing failure:** Execution aborted for the target station window. No alerts.

## Golden Rule
INVALID OR INSUFFICIENT EVIDENCE MUST NEVER CREATE A FALSE RISK ALERT.
The default system state is `FAIL SAFE` (Level 0/1).
