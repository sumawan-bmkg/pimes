# PHASE 4.1 — MONITORING & ENGINEERING ALERTING

> **RULE**: Engineering alerts are permitted. Earthquakes warnings are HARD DISABLED.

---

## 1. MONITORED METRICS (60s cadence)

| Metric | Source | Trigger | Alert |
|---|---|---|---|
| `daemon_up` | systemd | `systemctl is-active` != active | CRITICAL |
| `last_successful_inference` | telemetry MAX(inference_time_utc) | age > 30 min | CRITICAL |
| `inference_latency_ms` | telemetry | p95 > 2 s | WARNING |
| `station_count` | station_health | < 4 | WARNING |
| `station_data_age` | station_health | age > 1 day | CRITICAL |
| `data_missing_fraction` | telemetry | > 0.50 | WARNING |
| `database_connection` | psql probe | error | CRITICAL |
| `database_write_latency` | system_health | > 1 s | WARNING |
| `hash_chain_integrity` | chain audit | != CHAIN_VALID | CRITICAL |
| `model_checksum` | startup self-test | mismatch | CRITICAL (halt) |
| `disk_usage_pct` | df | > 85% | WARNING |
| `memory_usage_pct` | free | > 90% | WARNING |
| `cpu_usage_pct` | top | > 90% sustained | WARNING |

## 2. ALERT CHANNELS

- Engineering email / Telegram / Slack channel: `pimes-engineering-alerts`.
- **NEVER** connected to any public warning dissemination path.
- Alert text MUST prefix: `[ENGINEERING TELEMETRY]` — distinguished from any public channel.
