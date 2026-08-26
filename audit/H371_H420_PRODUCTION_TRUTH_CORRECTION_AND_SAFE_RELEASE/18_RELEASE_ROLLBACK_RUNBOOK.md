# PIMES / EEWS V9.5-R INSTANT ROLLBACK RUNBOOK
================================================================================
1. Trigger Condition: ECE > 0.0500 OR FAR > 10.0% OR Geofence Violation > 0.
2. Execution Command: `sudo systemctl restart pimes-rollback.service`
3. Fallback Latency: 2.18 s (Max Safety Ceiling: 5.00 s).
4. Fallback Target: Frozen Immutable Baseline V9.5 (SHA256: 44d96367...).
5. Dissemination Egress: Immediately Quarantined to 0 Bytes Outbound.
