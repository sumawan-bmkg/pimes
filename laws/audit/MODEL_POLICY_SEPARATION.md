# MODEL VS POLICY SEPARATION
## Architectural Rule
The neural network model must NEVER output the final LAWS state directly. Separation of concerns is absolute.

## Pipeline
1. **MODEL:** Outputs raw `activity score` and uncalibrated probabilities.
2. **CALIBRATOR:** Plugs `activity score` into Platt/Isotonic models to yield `calibrated probability`.
3. **TEMPORAL FILTER:** Analyzes trailing `calibrated probability` against persistence rules to prevent spike-driven alerts.
4. **SPATIAL CONSENSUS:** Evaluates multi-station network evidence.
5. **Kp/Dst:** Acts as an exogenous disturbance gate (Storms).
6. **WARNING POLICY:** Combines temporal, spatial, and storm data to transition LAWS state (`QUIET` / `LOW` / `ELEVATED` / `RISK`).
7. **ST-LAF:** Computes the spatio-temporal descriptive representation (evolution, fields).
8. **Magnitude Risk:** Fully isolated downstream probabilistic module estimating `P(M>=X)`.
