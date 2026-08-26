"""
PIMES V9.5-R — Secure Secrets Loader
Reads from /etc/pimes/secrets/pimes_secrets.env (production)
or d:/opt/pimes/secrets/pimes_secrets.env (local dev).

NEVER hardcode credentials in source code.
"""
import os
from pathlib import Path


def _load_secrets_env(path: Path) -> dict:
    """Parse a .env file into a dict (no external dependencies)."""
    secrets = {}
    if not path.exists():
        return secrets
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, _, val = line.partition("=")
        secrets[key.strip()] = val.strip()
    return secrets


def load() -> dict:
    """
    Load PIMES secrets in priority order:
    1. Environment variables (highest priority — set by systemd EnvironmentFile)
    2. /etc/pimes/secrets/pimes_secrets.env (production, mode 640)
    3. d:/opt/pimes/secrets/pimes_secrets.env (local dev)
    """
    candidates = [
        Path("/etc/pimes/secrets/pimes_secrets.env"),
        Path(r"d:\opt\pimes\secrets\pimes_secrets.env"),
    ]
    file_secrets = {}
    for c in candidates:
        if c.exists():
            file_secrets = _load_secrets_env(c)
            break

    # Environment variables override file
    keys = [
        "PIMES_SMTP_HOST", "PIMES_SMTP_PORT", "PIMES_SMTP_USE_TLS",
        "PIMES_SMTP_USER", "PIMES_SMTP_PASSWORD",
        "PIMES_EMAIL_FROM", "PIMES_EMAIL_RECIPIENTS",
        "PIMES_TELEGRAM_BOT_TOKEN", "PIMES_TELEGRAM_CHANNEL_ID",
        "PIMES_NOTIFY_ON_WATCH", "PIMES_NOTIFY_ON_SAFE_ABSTAIN",
        "PIMES_NOTIFY_ON_NO_WARNING",
    ]
    for k in keys:
        if k in os.environ:
            file_secrets[k] = os.environ[k]

    return file_secrets


def is_email_configured(secrets: dict) -> bool:
    return bool(secrets.get("PIMES_SMTP_HOST") and secrets.get("PIMES_SMTP_PASSWORD"))


def is_telegram_configured(secrets: dict) -> bool:
    return bool(secrets.get("PIMES_TELEGRAM_BOT_TOKEN") and secrets.get("PIMES_TELEGRAM_CHANNEL_ID"))
