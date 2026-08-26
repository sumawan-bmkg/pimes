# TECHNICAL DEBT
- **Coupling**: The alert logic is directly coupled to probability thresholds without temporal filter or spatial consensus.
- **Lack of ST-LAF**: No spatial/temporal consensus modeling. Single stations can trigger alert states.
- **Static Thresholds**: Anomaly and alert gates are hardcoded without hysteresis or policy definitions.
- **Windows vs WSL Path Pollution**: Hardcoded absolute paths `/opt/pimes` inside Python codebase (`config.py`, `predictor.py`) conflict with Windows host environments (`D:/opt/pimes`). Paths must be cross-platform compatible.
