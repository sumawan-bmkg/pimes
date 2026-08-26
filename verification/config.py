"""
verification/config.py — Configuration loader for PVV persistence and BMKG acquisition.

PIMES V9.5 / PVV Phase 4

Precedence (highest to lowest):
  1. Environment variables (PIMES_DB_*, PIMES_BMKG_*, PIMES_PVV_*)
  2. config/config.yaml (database: and bmkg: sections)
  3. shadow_v95/.env (DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD)

NEVER logs passwords, DSNs containing passwords, or secrets.
Redacts credentials in all error messages and __repr__.
"""

from __future__ import annotations

import os
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

log = logging.getLogger(__name__)

# ── Project root ──────────────────────────────────────────────────────────────
_HERE = Path(__file__).parent                   # verification/
_PROJECT_ROOT = _HERE.parent                    # /opt/pimes  (or d:\opt\pimes)
_CONFIG_YAML = _PROJECT_ROOT / "config" / "config.yaml"
_SHADOW_ENV = _PROJECT_ROOT / "shadow_v95" / ".env"


# ── Helpers ───────────────────────────────────────────────────────────────────

def _load_env_file(path: Path) -> dict:
    """Parse KEY=VALUE lines from a .env file.  Never echoes values."""
    result: dict = {}
    if not path.exists():
        return result
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            result[k.strip()] = v.strip().strip('"').strip("'")
    except Exception as exc:
        log.warning("Cannot read env file %s: %s", path.name, exc)
    return result


def _load_yaml_section(section: str) -> dict:
    """Load a top-level section from config/config.yaml without PyYAML dependency.
    Falls back to a hand-rolled minimal parser for simple key: value pairs."""
    if not _CONFIG_YAML.exists():
        return {}
    try:
        import yaml  # type: ignore
        with open(_CONFIG_YAML, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        return data.get(section, {}) or {}
    except ImportError:
        pass
    except Exception as exc:
        log.warning("Cannot parse config.yaml: %s", exc)
        return {}

    # Fallback: minimal yaml parser (no dependency)
    in_section = False
    result: dict = {}
    try:
        for line in _CONFIG_YAML.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped == f"{section}:":
                in_section = True
                continue
            if in_section:
                if stripped and not stripped.startswith(" ") and stripped.endswith(":"):
                    break  # new top-level section
                if ":" in stripped and not stripped.startswith("#"):
                    k, _, v = stripped.partition(":")
                    result[k.strip()] = v.strip()
    except Exception:
        pass
    return result


def _env(name: str, fallback: str = "") -> str:
    """Read environment variable; return fallback if not set."""
    return os.environ.get(name, fallback).strip()


def _env_int(name: str, fallback: int) -> int:
    raw = _env(name, "")
    if raw:
        try:
            return int(raw)
        except ValueError:
            log.warning("Invalid integer for %s=%r, using default %d", name, raw, fallback)
    return fallback


def _env_bool(name: str, fallback: bool) -> bool:
    raw = _env(name, "").lower()
    if raw in ("1", "true", "yes", "on"):
        return True
    if raw in ("0", "false", "no", "off"):
        return False
    return fallback


def _redact(s: str) -> str:
    """Replace all characters in a string with asterisks for safe logging."""
    return "*" * min(len(s), 8) if s else "<empty>"


# ── Config dataclasses ────────────────────────────────────────────────────────

@dataclass
class DatabaseConfig:
    host: str = "localhost"
    port: int = 5432
    dbname: str = "pimes"
    user: str = "pimesuser"
    password: str = field(default="", repr=False)  # never in repr

    def __repr__(self) -> str:
        return (
            f"DatabaseConfig(host={self.host!r}, port={self.port}, "
            f"dbname={self.dbname!r}, user={self.user!r}, password=***)"
        )

    def as_dsn_no_secret(self) -> str:
        """Return a DSN suitable for logging — no password."""
        return f"postgresql://{self.user}@{self.host}:{self.port}/{self.dbname}"

    def as_psycopg2_kwargs(self) -> dict:
        """Return keyword arguments for psycopg2.connect()."""
        return {
            "host": self.host,
            "port": self.port,
            "dbname": self.dbname,
            "user": self.user,
            "password": self.password,
        }


@dataclass
class BmkgConfig:
    enabled: bool = True
    base_url: str = "https://data.bmkg.go.id/DataMKG/TEWS"
    timeout_seconds: int = 30
    max_retries: int = 3
    retry_backoff_seconds: float = 5.0
    acquisition_interval_minutes: int = 15
    payload_archive_dir: str = "shadow_v95/payloads/bmkg"

    def endpoint_url(self, filename: str) -> str:
        return f"{self.base_url.rstrip('/')}/{filename}"


@dataclass
class PvvConfig:
    prediction_window_hours: int = 24


@dataclass
class VerificationConfig:
    db: DatabaseConfig = field(default_factory=DatabaseConfig)
    bmkg: BmkgConfig = field(default_factory=BmkgConfig)
    pvv: PvvConfig = field(default_factory=PvvConfig)

    def __repr__(self) -> str:
        return (
            f"VerificationConfig(db={self.db!r}, "
            f"bmkg={self.bmkg!r}, pvv={self.pvv!r})"
        )


# ── Loader ────────────────────────────────────────────────────────────────────

def load_config() -> VerificationConfig:
    """
    Load VerificationConfig from environment + config files.

    Priority: env vars > config.yaml > shadow_v95/.env > defaults.
    Never raises on missing credentials — callers must validate before use.
    """
    # Layer 1: shadow_v95/.env (lowest priority — base layer)
    shadow = _load_env_file(_SHADOW_ENV)

    # Layer 2: config/config.yaml
    yaml_db = _load_yaml_section("database")
    yaml_bmkg = _load_yaml_section("bmkg")
    yaml_pvv = _load_yaml_section("pvv")

    # ── Database ──────────────────────────────────────────────────────────────
    db_host = (
        _env("PIMES_DB_HOST")
        or _env("PGHOST")
        or yaml_db.get("host", "")
        or shadow.get("DB_HOST", "")
        or "localhost"
    )
    db_port = int(
        _env("PIMES_DB_PORT")
        or _env("PGPORT")
        or yaml_db.get("port", "")
        or shadow.get("DB_PORT", "")
        or 5432
    )
    db_name = (
        _env("PIMES_DB_NAME")
        or _env("PGDATABASE")
        or yaml_db.get("database", "")
        or shadow.get("DB_NAME", "")
        or "pimes"
    )
    db_user = (
        _env("PIMES_DB_USER")
        or _env("PGUSER")
        or yaml_db.get("user", "")
        or shadow.get("DB_USER", "")
        or "pimesuser"
    )
    db_password = (
        _env("PIMES_DB_PASSWORD")
        or _env("PGPASSWORD")
        or yaml_db.get("password", "")
        or shadow.get("DB_PASSWORD", "")
        or ""
    )

    db = DatabaseConfig(
        host=db_host,
        port=db_port,
        dbname=db_name,
        user=db_user,
        password=db_password,
    )

    # ── BMKG ─────────────────────────────────────────────────────────────────
    bmkg = BmkgConfig(
        enabled=_env_bool("PIMES_BMKG_ENABLED", bool(yaml_bmkg.get("enabled", True))),
        base_url=(
            _env("PIMES_BMKG_BASE_URL")
            or str(yaml_bmkg.get("base_url", "https://data.bmkg.go.id/DataMKG/TEWS"))
        ),
        timeout_seconds=_env_int(
            "PIMES_BMKG_TIMEOUT_SECONDS",
            int(yaml_bmkg.get("timeout_seconds", 30)),
        ),
        max_retries=_env_int(
            "PIMES_BMKG_MAX_RETRIES",
            int(yaml_bmkg.get("max_retries", 3)),
        ),
        retry_backoff_seconds=float(
            _env("PIMES_BMKG_RETRY_BACKOFF_SECONDS")
            or yaml_bmkg.get("retry_backoff_seconds", 5.0)
        ),
        acquisition_interval_minutes=_env_int(
            "PIMES_BMKG_ACQUISITION_INTERVAL_MINUTES",
            int(yaml_bmkg.get("acquisition_interval_minutes", 15)),
        ),
        payload_archive_dir=(
            _env("PIMES_BMKG_PAYLOAD_ARCHIVE_DIR")
            or str(yaml_bmkg.get("payload_archive_dir", "shadow_v95/payloads/bmkg"))
        ),
    )

    # ── PVV ───────────────────────────────────────────────────────────────────
    pvv = PvvConfig(
        prediction_window_hours=_env_int(
            "PIMES_PVV_PREDICTION_WINDOW_HOURS",
            int(yaml_pvv.get("prediction_window_hours", 24)),
        ),
    )

    # ── Validate ──────────────────────────────────────────────────────────────
    _validate_config(db, bmkg, pvv)

    log.info(
        "VerificationConfig loaded: db=%s, bmkg.enabled=%s, pvv.window=%dh",
        db.as_dsn_no_secret(),
        bmkg.enabled,
        pvv.prediction_window_hours,
    )

    return VerificationConfig(db=db, bmkg=bmkg, pvv=pvv)


def _validate_config(db: DatabaseConfig, bmkg: BmkgConfig, pvv: PvvConfig) -> None:
    """Validate config values. Raises ValueError on invalid settings."""
    errors = []

    if db.port < 1 or db.port > 65535:
        errors.append(f"db.port={db.port} is not a valid port number")

    if bmkg.timeout_seconds < 1:
        errors.append(f"bmkg.timeout_seconds={bmkg.timeout_seconds} must be >= 1")

    if bmkg.max_retries < 0:
        errors.append(f"bmkg.max_retries={bmkg.max_retries} must be >= 0")

    if bmkg.retry_backoff_seconds < 0:
        errors.append(f"bmkg.retry_backoff_seconds={bmkg.retry_backoff_seconds} must be >= 0")

    if bmkg.acquisition_interval_minutes < 1:
        errors.append(
            f"bmkg.acquisition_interval_minutes={bmkg.acquisition_interval_minutes} must be >= 1"
        )

    if pvv.prediction_window_hours < 1 or pvv.prediction_window_hours > 168:
        errors.append(
            f"pvv.prediction_window_hours={pvv.prediction_window_hours} must be 1–168"
        )

    if not bmkg.base_url.startswith("https://"):
        errors.append(
            f"bmkg.base_url must start with https:// (got {bmkg.base_url!r})"
        )

    if errors:
        raise ValueError(
            "VerificationConfig validation failed:\n  " + "\n  ".join(errors)
        )


# ── Singleton cache ───────────────────────────────────────────────────────────

_cached_config: Optional[VerificationConfig] = None


def get_config() -> VerificationConfig:
    """Return cached config; load on first call."""
    global _cached_config
    if _cached_config is None:
        _cached_config = load_config()
    return _cached_config


def reset_config() -> None:
    """Clear cached config (used in tests to force reload)."""
    global _cached_config
    _cached_config = None
