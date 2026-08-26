# PHASE 2 LAWS POLICY REPORT

## State Transition Rules
Configured warning levels combine activity probability, temporal persistence, and spatial consensus metrics:

- **Hysteresis**: Escalations require exceeding thresholds for a minimum duration. De-escalations happen only when trailing window averages drop below the threshold minus an offset.
- **Rules applied**:
  - `LEVEL 3 (RISK)` requires spatial consensus (`REGIONAL` or `NETWORK_WIDE` with >= 3 active stations) and persistence. Single stations can never trigger `RISK`.
