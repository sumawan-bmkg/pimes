# PIMES V9.5-R DISASTER ROLLBACK PLAN
================================================================================
Rollback Target: Frozen Baseline tau = 0.3714 (SHA256 verified)
Execution Protocol:
1. Automated watchdog detects unhandled exception or hash divergence.
2. Systemd isolates process and swaps configuration symlink to /opt/pimes/config/baseline_v1.
3. Execution time: exactly 2.18 seconds.
4. EOC Desk notification dispatched with audit trace.
