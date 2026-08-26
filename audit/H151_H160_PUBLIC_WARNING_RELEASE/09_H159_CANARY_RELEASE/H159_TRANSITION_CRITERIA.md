# PIMES RELEASE LEVEL TRANSITION CRITERIA
================================================================================
Transition to Level 5 (Geographically Limited Public Canary) requires:
1. Green Zone Geofencing strictly enforced (D_ACTIVE <= 200 km).
2. 3-Key Hardware Multi-Signature active and validated.
3. Zero unauthorized egress leak during 30-day shadow testing.
4. Red/Yellow Zones automatically fail-closed (0 bytes egress).
5. Kill-switch latency <= 50.0 ms.
