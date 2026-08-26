# PHYSICS FEATURE SAFETY AUDIT
## Base Representation
Current representation is `[H, Z, log10(Z/H)]`.

## Safety Constraints Check
- **H == 0 / Z == 0:** Division by zero must be prevented by adding `epsilon` (e.g., `1e-6`) to the denominator.
- **Very small H / Very small Z:** Epsilon guarantees finite ratio, but extreme physical anomalies might still spike the log-ratio.
- **Negative values:** Physical amplitudes are taken as absolute values in current formulation `ratio = (abs(Z) + epsilon) / (abs(H) + epsilon)` before log.
- **NaN / Inf:** CWT arrays must be scrubbed for NaNs pre-filtering. The ratio bounds must clip `log10(ratio)` to a safe numerical range (e.g., `[-10, 10]`).

## Verdict
Mathematics are sound but require robust implementation wrappers for NaN/Inf/Epsilon handling during inference to prevent pipeline crashes.
