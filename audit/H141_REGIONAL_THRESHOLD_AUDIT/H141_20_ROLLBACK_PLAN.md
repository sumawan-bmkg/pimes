# H141 ROLLBACK & DISASTER RECOVERY PLAN
================================================================================
Rollback Triggers:
- Sudden divergence in alert rate (> 5 alerts/day).
- Station network drop (> 3 stations offline).
- Corruption of shadow ledger.
Fallback:
- Instant switch to global baseline tau = 0.3714 in < 50 ms.
