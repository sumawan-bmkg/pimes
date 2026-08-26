# H771 — FOUR-GATE DECISION ENGINE SPECIFICATION
================================================================================
GATE A (Observability): Physical sensor availability ∧ D_ACTIVE <= 200 km.
GATE B (Data Validity): GPS Lock ∧ Telemetry Continuity ∧ O4 Space Weather Lockout.
GATE C (Scientific Decision): Calibrated Probability >= 0.3714 ∧ Frozen Model.
GATE D (Governance): 3 Ed25519 Hardware Keys ∧ CAP-v1.2 XML Schema ∧ Uncertainty Disclosure.
POLICY: Fail-Closed if ANY gate fails (0 Bytes Public Egress).
