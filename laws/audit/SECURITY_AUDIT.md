# SECURITY AUDIT
- **Hardcoded Credentials**: Found DB credentials and API keys inside `/opt/pimes/laws/runtime/config/runtime.yaml` and `/opt/pimes/config/db.yaml`.
- **Environment Isolation**: No active `.env` ingestion for secrets.
- **Vulnerability**: Restrictive API authentication exists (`enable_api_key`), but keys are hardcoded. Must migration keys to ENV vars.
- **Rollback**: Hardcoded scripts make rollback of code changes slow. Require structured Docker-compose setups.
