# PHASE 1 DATA QUALITY REPORT

## Ingestion Gating Rules
The system evaluates ULF data streams against the rules configured inside `config/quality.yaml`:

- **Gaps detection**: Timestamps are checked for consecutive missing blocks with a 1-second tolerance threshold.
- **State assignment**:
  - `GOOD`: Clean streams meeting exact sampling rates.
  - `DEGRADED`: Replaced minor values/Infs but below 10% tolerance limit.
  - `INVALID`: High gaps or NaN values; blocks all downstream warning triggers.
