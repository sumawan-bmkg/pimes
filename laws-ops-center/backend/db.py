"""
Database connection pool — READ-ONLY.

Provides asyncpg connection pool + query helpers.
Every query goes through SELECT only. No INSERT/UPDATE/DELETE/DDL.
"""

import asyncpg
import yaml
from pathlib import Path

_pool: asyncpg.Pool | None = None

CONFIG_PATH = Path(__file__).parent.parent / "loc.yaml"


def load_config() -> dict:
    with open(CONFIG_PATH) as f:
        return yaml.safe_load(f)


async def get_pool() -> asyncpg.Pool:
    global _pool
    if _pool is None or _pool._closed:
        cfg = load_config()["database"]
        _pool = await asyncpg.create_pool(
            host=cfg["host"],
            port=cfg["port"],
            database=cfg["name"],
            user=cfg["user"],
            password=cfg["password"],
            min_size=cfg.get("pool_min", 2),
            max_size=cfg.get("pool_max", 5),
            # Read-only enforced at pool level via init callback
            init=_enforce_readonly,
        )
    return _pool


async def _enforce_readonly(conn: asyncpg.Connection):
    """Set session to read-only mode on every connection."""
    await conn.execute("SET default_transaction_read_only = on;")


async def query(sql: str, *args):
    """Execute a read-only SELECT query. Returns list of dicts."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(sql, *args)
        return [dict(r) for r in rows]


async def query_one(sql: str, *args):
    """Execute a read-only SELECT query. Returns single dict or None."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(sql, *args)
        return dict(row) if row else None


async def query_scalar(sql: str, *args):
    """Execute a read-only SELECT query. Returns first value."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(sql, *args)
        if row:
            return row[0]
        return None


async def close_pool():
    global _pool
    if _pool and not _pool._closed:
        await _pool.close()
        _pool = None
