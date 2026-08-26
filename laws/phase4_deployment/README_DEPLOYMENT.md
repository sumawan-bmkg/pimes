# PHASE 4.1 — UBUNTU DEPLOYMENT PACKAGE

> **PACKAGE_VERSION**: 1.0  
> **TARGET**: Ubuntu production server  
> **MODE**: PROSPECTIVE SHADOW TELEMETRY (PUBLIC_WARNING = HARD DISABLED)

---

## PURPOSE

Deploy the frozen MAGNITU V9.5 + LAWS + ST-LAF + Storm Gate pipeline as a
prospective operational shadow telemetry system collecting immutable 6-12 month
out-of-sample evidence.

## GOVERNANCE CONTRACT

- **MODEL = FROZEN** (no retrain, no checkpoint swap, no threshold tuning)
- **THRESHOLDS = FROZEN** (LAWS 0.53/0.63/0.73, Storm Gate Kp>4 or Dst<-30)
- **PUBLIC WARNING = HARD DISABLED** (zero alert code paths)
- **SCIENTIFIC EVALUATION = AFTER prospective period**, once, preregistered

## CONTENTS

| Path | Purpose |
|---|---|
| `deploy.sh` | **Ubuntu orchestrator** — 12-step sequence, abort-on-fail |
| `PRE_DEPLOYMENT_CHECKLIST.md` | Verify environment before touching /opt/pimes |
| `POST_DEPLOYMENT_VALIDATION.md` | Verify first production record + APIs |
| `ROLLBACK_RUNBOOK.md` | How to restore if deployment fails |
| `deploy/phase4_1_schema.sql` | PostgreSQL DDL (6 tables + immutability trigger) |
| `deploy/phase4_1_01_postgresql_migration.py` | SQLite→PG migration + T0 init (reads env file) |
| `deploy/PHASE4_PRODUCTION_MANIFEST.json` | Locked versions + SHA256 |
| `deploy/env/phase4.env.template` | Secrets template (chmod 600, never committed) |
| `deploy/systemd/pimes-phase4-shadow.service` | Hardened systemd unit (non-root) |
| `deploy/nginx/pimes-phase4-api.conf` | TLS reverse proxy (read-only API) |
| `deploy/scripts/phase4_backup.sh` | pg_dump + SHA256 + retention |
| `deploy/scripts/phase4_restore.sh` | Restore to scratch DB + integrity check |
| `deploy/scripts/phase4_monitor.sh` | 60s system health writer |
| `validation/production_acceptance_gate.py` | 24-gate acceptance runner (env-file aware) |
| `validation/verify_postgresql.py` | PG connectivity/schema check |
| `validation/verify_hash_chain.py` | Chain recomputation + tamper detection |
| `validation/verify_model_integrity.py` | Checkpoint/preproc/config SHA256 vs manifest |
| `validation/verify_prospective_clock.py` | T0 initialization check |

## DEPLOYMENT (UBUNTU)

```bash
# 1. Complete PRE_DEPLOYMENT_CHECKLIST.md (snapshot, env audit, role, env file)
# 2. Place package:
sudo mkdir -p /opt/pimes/laws
sudo cp -r phase4_deployment /opt/pimes/laws/phase4_deployment
sudo chown -R laws:laws /opt/pimes/laws/phase4_deployment

# 3. Migrate (SQLite ENGINEERING_TEST records -> PG, then TRUNCATE to T0):
cd /opt/pimes/laws/phase4_deployment
python3 deploy/phase4_1_01_postgresql_migration.py --env-file /etc/pimes/phase4.env

# 4. Run orchestrator (24 acceptance gates + systemd + first record + API audit + backup/restore):
sudo bash deploy.sh --env-file /etc/pimes/phase4.env
```

## CRITICAL STATUS RULES

```
WINDOWS DEV GATE    → 17/24 PASS, 7 NOT_TESTABLE (environment lacks PG/systemd)
UBUNTU PROD GATE    → target 24/24 PASS
PHASE4_PRODUCTION_GO = TRUE   only after 24/24 on Ubuntu
PHASE4_PRODUCTION_GO = FALSE  on ANY failure. No bypass. No tuning.
```
