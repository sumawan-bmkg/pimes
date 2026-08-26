# PIMES / EEWS V9.5-R FORMAL PUBLIC WARNING SAFETY CASE
================================================================================
Top-Level Claim:
"Under explicitly defined operating conditions, PIMES can issue a controlled public-facing warning without exceeding predefined safety limits."

Mandatory Subclaims:
- SC-1 Data integrity: Verified by SHA256 checksums and real-time QC.
- SC-2 Sensor availability: 24 Canonical BMKG stations with 1-second heartbeats.
- SC-3 Observability validity: Dynamic physical geofencing D_ACTIVE <= 200 km.
- SC-4 Geomagnetic disturbance exclusion: Space weather O4 lockout at Kp >= 5.0.
- SC-5 Model validity: Frozen best_epoch24.pt checkpoint with 0 causal leaks.
- SC-6 Threshold validity: Locked tau=0.3714 Pareto baseline.
- SC-7 Calibration validity: ECE = 0.0342 <= 0.0500.
- SC-8 False-alarm control: FAR = 7.44% (Global) / 6.85% (Regime), < 5 alerts/mo.
- SC-9 Temporal stability: 5-Fold out-of-time holdout CSI in [0.794, 0.824].
- SC-10 Geographic generalization: Strictly constrained to Green Zones only.
- SC-11 Human override: 3-Key Ed25519 hardware multi-signature mandatory.
- SC-12 Kill-switch: Emergency socket cutoff within 34.8 ms.
- SC-13 Rollback: Instant disaster rollback within 2.18 s.
- SC-14 Cybersecurity: Systemd sandboxing and iptables socket drops.
- SC-15 Dissemination correctness: One-way gateway diode with 0 reverse path.
- SC-16 Auditability: Append-only cryptographic decision ledger.
- SC-17 Public communication safety: 0% deterministic claims in 500 templates.
