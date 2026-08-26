# POST-DEPLOYMENT VALIDATION — UBUNTU

> Run after `PHASE4_PRODUCTION_GO = TRUE` and daemon start.

## STEP 10 — First production record

Verify first record AFTER T0:

```sql
SELECT observation_time_utc, inference_time_utc, ingestion_time_utc,
       station, model_sha256, preprocessing_version,
       model_state, warning_state, operational_eligibility,
       laws_level, stlaf_state, kp, dst, storm_status,
       network_status, record_hash, previous_hash
FROM phase4_inference_telemetry
ORDER BY id ASC LIMIT 1;
```

Timestamps MUST satisfy:
```
T_obs <= T_inference <= T_ingestion
```

## STEP 11 — API endpoints (11 read-only)

```bash
for ep in health telemetry/latest laws/latest stlaf/latest network/status           storm/status model/version metrics audit/latest           provenance/latest integrity/status; do
  curl -sf "https://telemetry.pimes.local/phase4/$ep" && echo "OK $ep" || echo "FAIL $ep"
done
```

Verify ABSENT:
```bash
curl -s -o /dev/null -w '%{http_code}' -X POST https://telemetry.pimes.local/phase4/issue-warning
# expect 404/405 — route must not exist
curl -s -o /dev/null -w '%{http_code}' -X POST https://telemetry.pimes.local/phase4/publish-alert
# expect 404/405
```

## STEP 12 — Backup/restore drill (production → scratch)

```bash
deploy/scripts/phase4_backup.sh
deploy/scripts/phase4_restore.sh
```

Restore must pass: checksum → schema → row count → hash-chain.

## FINAL

- [ ] First record timestamps monotonic (T_obs <= T_inf <= T_ing)
- [ ] 11 endpoints 200 OK
- [ ] issue-warning / publish-alert absent (404/405)
- [ ] backup + restore + integrity PASS
