# LIVE COVERAGE AUTHORITY ENGINE SPECIFICATION
================================================================================
The Coverage Authority Engine is an autonomous safety-interlock service executing in real-time before model risk assessment.

### 1. DYNAMIC D_ACTIVE CALCULATION RULES:
- `D_ACTIVE` is calculated strictly using stations where `STATION_INCLUDED_IN_TENSOR = TRUE`.
- Offline, stale (>300s), or QC-failed stations are dynamically excluded.
- Haversine geodesic distance is computed to the target candidate hypocenter.

### 2. THREE-TIER COVERAGE ZONING:
1. **GREEN ZONE (0 - 200 km)**:
   - Validated Core Operating Envelope.
   - POD = 100%, High SNR (>= +7.2 dB).
   - Qualified for Internal Alert & Controlled Pilot.
2. **YELLOW ZONE (200 - 250 km)**:
   - Empirical Transition Zone.
   - Marginal observability; Requires multi-station coherence confirmation (r >= 0.70).
   - Automatic Public Warning strictly FORBIDDEN.
3. **RED ZONE (> 250 km)**:
   - Unobservable / Blind Zone (e.g. Flores Sea Mw 7.68 at D = 353.2 km).
   - Automatic FAIL-CLOSED (P = 0.0, Zero Alert Dispatched).
