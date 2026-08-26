# ROLLBACK RUNBOOK — UBUNTU

> If any mandatory gate fails: STOP. Do not bypass. Do not tune.

## ROLLBACK SCENARIOS

### A. Daemon unhealthy after start

```bash
sudo systemctl stop pimes-phase4-shadow.service
sudo systemctl disable pimes-phase4-shadow.service
journalctl -u pimes-phase4-shadow.service -n 200   # diagnose first
```

### B. Database corrupted / chain broken

1. Stop daemon.
2. Restore latest verified backup to scratch DB, verify chain:
   ```bash
   deploy/scripts/phase4_restore.sh
   ```
3. If scratch verifies: restore across:
   ```bash
   pg_restore -h 127.0.0.1 -U laws -d phase4_telemetry --clean --no-owner latest.dump
   ```
4. Re-run acceptance gate.

### C. Full revert to pre-deployment state

```bash
sudo systemctl stop pimes-phase4-shadow.service
sudo systemctl disable pimes-phase4-shadow.service
sudo tar -xzf /opt/pimes_backup_pre_phase4_1.tar.gz -C /
```

## RULES

- Never restore over a healthy production DB without scratch verification first.
- Never delete `phase4_inference_telemetry` rows (immutability trigger blocks it anyway).
- Escalate: any CHAIN_BROKEN or checksum mismatch = CRITICAL incident.
