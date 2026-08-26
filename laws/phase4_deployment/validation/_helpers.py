"""Phase 4.1 — shared helpers for validation scripts (Ubuntu paths)."""
from __future__ import annotations

import sys
from pathlib import Path

ENV_FILE = Path("/etc/pimes/phase4.env")


def load_env_file(path: Path = ENV_FILE) -> dict:
    """Parse KEY=VALUE lines from env file. Returns dict. Never echoes secrets."""
    env = {}
    if not path.exists():
        return env
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def get_db_url(env_path: Path = ENV_FILE) -> str:
    """Build postgresql:// URL from env file. NEVER from CLI password."""
    env = load_env_file(env_path)
    user = env.get("PGUSER", "laws")
    pw = env.get("PGPASSWORD", "")
    host = env.get("PGHOST", "127.0.0.1")
    port = env.get("PGPORT", "5432")
    db = env.get("PGDATABASE", "phase4_telemetry")
    if not pw:
        raise RuntimeError(f"No PGPASSWORD in {env_path}. Refusing anonymous connection.")
    return f"postgresql://{user}:{pw}@{host}:{port}/{db}"
