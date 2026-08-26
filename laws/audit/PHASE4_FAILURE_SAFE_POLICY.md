# PHASE 4 — FAILURE-SAFE OPERATIONAL POLICY

> **STATUS**: ACTIVE  
> **RULE ENFORCED**: Any data gap, signal corruption, NaN, model error, or network outage MUST return deterministic fallback states without process crashes or issuing false warnings.

---

## 1. FAILURE CODE MATRIX & FALLBACK ACTIONS

| Trigger Condition | Failure Code | Warning State | Operational Eligibility | Policy Action |
|---|---|---|---|---|
| Missing / corrupted H/D/Z signal file | `DATA_UNAVAILABLE` | `L0_QUIET` | `DATA_UNAVAILABLE` | Log event, skip inference |
| Signal contains > 50% NaNs | `DATA_UNAVAILABLE_NAN` | `L0_QUIET` | `DATA_UNAVAILABLE` | Apply gap mask, fallback to L0 |
| Short / truncated signal (< 86,400s) | `DATA_TRUNCATED` | `L0_QUIET` | `DATA_UNAVAILABLE` | Log truncation, skip window |
| V9.5 Checksum mismatch on startup | `MODEL_CHECKSUM_FAIL` | `L0_QUIET` | `INSUFFICIENT` | Halt daemon, alert engineering |
| Model inference / PyTorch exception | `MODEL_UNAVAILABLE` | `L0_QUIET` | `INSUFFICIENT` | Log exception, alert engineering |
| Active station count $\le 1$ | `NETWORK_INSUFFICIENT` | `L0_QUIET` | `INSUFFICIENT` | Suspend ST-LAF consensus warnings |
| Database connection failure | `DATABASE_UNAVAILABLE` | `L0_QUIET` | `INSUFFICIENT` | Buffer telemetry locally in memory |

---

## 2. HARD SAFETY GUARANTEE

Under NO circumstances will a system failure trigger a warning escalation ($L_1..L_3$). Every exception forces `WARNING_STATE = L0_QUIET` and `PUBLIC_WARNING_STATE = DISABLED`.
