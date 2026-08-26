# PATH DEPENDENCY AUDIT
## Classification
- **A = Safe**: Dynamic paths (`Path(__file__).resolve().parent`).
- **B = Configuration-dependent**: Evaluated at runtime via config loading.
- **C = Deployment-breaking**: Hardcoded absolute root assumptions (Windows/Linux mix).

## Occurrences
- `runtime/config.py`: `Path("/opt/pimes")` — [**C**] Hardcoded absolute Linux path. Breaks on Windows.
- `runtime/predictor.py`: `Path("/opt/pimes")` — [**C**] Hardcoded root.
- `runtime/load_model.py`: `Path("/opt/pimes")` — [**C**] Hardcoded root.
- `deploy_to_ubuntu.sh`: `D:/opt/pimes/laws/.ssh/id_ed25519` — [**C**] Hardcoded Windows SSH key path.
- `training/config_v95.py`: `d:/opt/pimes/laws/checkpoints/v8_supcon_best.pth` — [**C**] Hardcoded Windows drive path.
- `start.ps1`: Dynamic extraction of `$ScriptDir` — [**A**] Safe for Windows but PowerShell specific.

## Future Canonical Root
`/opt/pimes/laws` will be the canonical production root.
All runtime paths must eventually be resolved through configuration injected via environment or a unified `laws_policy.yaml` configuration.
