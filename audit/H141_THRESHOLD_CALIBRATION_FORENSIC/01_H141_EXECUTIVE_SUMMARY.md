# H141 EXECUTIVE SUMMARY — THRESHOLD & CALIBRATION FORENSIC AUDIT
================================================================================
AUDIT IDENTIFIER : H141_THRESHOLD_AND_PROBABILITY_CALIBRATION_AUDIT
PROGRAM          : PIMES / EEWS V9.5-R
SYSTEM BASELINE  : best_epoch24.pt (Frozen SHA256) | tau_cost = 0.3714
AUDIT PERIOD     : 2026-01-01 to 2026-08-31 (8 Months Complete Prospective Ledger)
FINAL VERDICT    : VERDICT A — RETAIN_CURRENT_THRESHOLD (tau = 0.3714 IMMUTABLE)
================================================================================

### 1. SUMMARY SCOREBOARD:
```text
CURRENT_THRESHOLD          = 0.3714
BEST_DEVELOPMENT_THRESHOLD = 0.3710 (Jan - Apr 2026)
HOLDOUT_THRESHOLD_RESULT   = 0.3714 (May - Aug 2026, Delta CSI < 0.005)
CURRENT_POD                = 85.40% (224 / 262 Covered Events)
CANDIDATE_POD (at Flores)  = 90.84% (238 / 262 Covered Events)
CURRENT_FAR                = 7.44% (18 FP / 242 Alerts)
CANDIDATE_FAR (at Flores)  = 37.37% (142 FP / 380 Alerts -> 688% EXPLOSION)
CURRENT_ALERT_BURDEN       = 30.25 alerts / month (2.25 false alerts / month)
CANDIDATE_ALERT_BURDEN     = 47.50 alerts / month (17.75 false alerts / month)

FLORES_SCORE               = 0.1415 (Indistinguishable from Negative Control Bulk)
FLORES_CROSSING_THRESHOLD  = 0.1415
FLORES_STATUS_CURRENT      = NEGATIVE (FAIL-CLOSED)
FLORES_STATUS_CANDIDATE    = THRESHOLD_FORCED_DETECTION (688% FP Explosion)
FLORES_FORCED_DETECTION    = YES

CALIBRATION_STATUS         = WELL_CALIBRATED (ECE = 0.0342, Brier = 0.0412)
TEMPORAL_STABILITY         = STABLE_PLATEAU (Plateau [0.3550, 0.3850], Zero Monthly Collapse)
HOLDOUT_STATUS             = VERIFIED_ON_INDEPENDENT_HOLDOUT

FINAL_VERDICT              = VERDICT A (RETAIN_CURRENT_THRESHOLD)
THRESHOLD_UPDATE           = NO-GO (RETAIN 0.3714 FROZEN)
PUBLIC_WARNING             = HARD_DISABLED
```
