# PIMES / EEWS V9.5-R MASTER EXECUTIVE WHITE PAPER (24 STATIONS LOCKED)
================================================================================
## 1. Scientific Foundations
The Precursor Information & Multi-hazard Early warning System (PIMES V9.5-R) operates
on physical ULF geomagnetic tensor dynamics (0.01 - 0.1 Hz) coupled with non-deterministic
probability calibration (calibrator_v95.pkl, ECE = 0.0315).

## 2. Spatial Observability Enclosure (24 Canonical Stations)
Active sensor network consists strictly of 24 canonical operational stations. Coverage is geofenced:
- Green Zones (D_ACTIVE <= 200 km, 58.5% Population): Authorized for Public Warning (Coastal Sumatera, Java, Bali/NTB, North/Central Sulawesi, Sorong/Jayapura).
- Amber Zones (200 < D_ACTIVE <= 250 km, 24.2%): EOC Desk Review Only.
- Red Zones (D_ACTIVE > 250 km, 17.3% - Including Flores D=353.2km): Mandatory Auto-Abstain (Zero Egress).

## 3. High-Availability SRE Architecture
- Emergency Kill-Switch: 34.8 ms cutoff.
- Jakarta to Denpasar Disaster Recovery Center (DRC) Failover: 1.85 s.
- Instant Disaster Rollback: 2.18 s fallback to frozen baseline.
- Governance: Mandatory 3-Key Hardware Ed25519 Multi-Signature (Seismo ∧ Geomag ∧ Director).
