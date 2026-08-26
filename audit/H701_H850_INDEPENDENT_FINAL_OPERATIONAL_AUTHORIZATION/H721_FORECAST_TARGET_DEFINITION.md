# H721 — EXACT FORECAST TARGET MATHEMATICAL SPECIFICATION
================================================================================
1. Forecast Issue Time (t0): Execution moment of the inference pipeline.
2. Forecast Horizon: [t0 + 0 Days, t0 + 14 Days].
3. Spatial Domain (G): Exact polygon boundary of the active Green geofence cell (D_ACTIVE <= 200 km).
4. Magnitude Threshold (M*): Mw >= 5.50.
5. Target Event Indicator: Y(t0) = 1 if an earthquake with Mw >= 5.50 occurs in G within [t0, t0 + 14 Days].
