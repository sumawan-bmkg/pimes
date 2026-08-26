# LAWS STATE MACHINE CONTRACT
## 4-Level Operational Engine
States are rigid and bounded by chronological thresholds.

- **LEVEL 0 = QUIET**
  - **Condition:** Normal background activity. No persistent elevation.
- **LEVEL 1 = LOW**
  - **Condition:** Activity above baseline but insufficient chronological persistence or spatial consensus.
- **LEVEL 2 = ELEVATED**
  - **Condition:** Persistent activity elevation exceeding temporal threshold with meaningful single/multi-station evidence.
- **LEVEL 3 = RISK**
  - **Condition:** High and persistent activity, verified spatial consensus, acceptable data quality, and NOT masked by severe Kp/Dst storm conditions.

## State Transitions
Transitions require chronological progression (e.g., `QUIET` → `LOW` → `ELEVATED` → `RISK`). De-escalation uses hysteresis (e.g., `RISK` → `ELEVATED`).
No raw threshold parameters are defined yet; must be empirically validated via operational replay.
