# STORM GATE CONTRACT
## Concept
Exogenous solar wind or magnetospheric disturbances (geomagnetic storms) contaminate local ULF readings. The Storm Gate acts as a suppressive filter.

## Storm States
- **NORMAL:** Kp < 4. No interference.
- **WATCH:** Kp == 4. Reduced confidence.
- **DISTURBED:** 4 < Kp < 6. Activity alerts flagged as storm-contaminated.
- **SEVERE:** Kp >= 6 or |Dst| >= 100 nT. RISK states are suppressed; warnings downgraded or withheld.

## Rule
Geomagnetic storm periods must be archived in the database with their storm-contamination flag, rather than silently deleted, to maintain auditability.
