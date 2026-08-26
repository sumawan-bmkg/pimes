# PHASE 2 STATION ROBUSTNESS

## Dropout Evaluations
Evaluated spatial stability via simulated station dropdowns:

- **Leave-One-Station-Out (LOSO)**: Dropping individual stations causes minor de-escalation of alert levels, but maintains spatial network states.
- **50% Availability Drop**: Spatial state transitions from `NETWORK_WIDE` to `REGIONAL` or `MULTI_STATION`. Trigger rates for `RISK` decline, protecting against false alarms.
- **25% Availability Drop**: The warning policy restricts level escalations to `LEVEL 2 (ELEVATED)` maximum, demonstrating fallback stability.
