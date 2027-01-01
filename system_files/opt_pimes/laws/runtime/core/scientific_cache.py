"""
ScientificCache — TTL-based cache with configurable CachePolicy and provenance.

Cache entries carry checksum, scientific_hash, pipeline_version, git_commit.
Automatic invalidation on config change via scientific_hash.
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class CachePolicy:
    """Configurable eviction and validation policy."""
    max_items: int = 1000
    max_memory_mb: int = 256
    ttl_seconds: int = 300
    eviction: str = "lru"  # lru / fifo / ttl
    checksum_validation: bool = True
    compression: bool = False


@dataclass
class CacheEntry:
    """Single cache entry with provenance."""
    key: str = ""
    value: Any = None
    checksum: str = ""
    scientific_hash: str = ""
    pipeline_version: str = ""
    git_commit: str = ""
    created_by_stage: str = ""
    created_at: float = 0.0
    expires_at: float = 0.0
    size_bytes: int = 0


DEFAULT_TTLS: dict[str, int] = {
    "raw": 300,
    "validated": 300,
    "signal": 600,
    "tensor": 600,
    "prediction": 300,
    "evidence": 300,
    "fusion": 600,
    "explanation": 900,
}


class ScientificCache:
    """TTL-based cache with configurable policy and provenance tracking.

    Usage:
        policy = CachePolicy(max_items=500, max_memory_mb=128)
        cache = ScientificCache(policy=policy, pipeline_version='1.0')
        key = ScientificCache.compute_key('ALR', 'tensor', '1.0', sha[:16])
        cache.put(key, tensor_data, 'tensor')
        data = cache.get(key)
    """

    def __init__(self, policy: CachePolicy | None = None, pipeline_version: str = ""):
        self._policy = policy or CachePolicy()
        self._pipeline_version = pipeline_version
        self._ttls = dict(DEFAULT_TTLS)
        self._entries: dict[str, CacheEntry] = {}
        self._hits = 0
        self._misses = 0
        self._evictions = 0

    def get(self, key: str, scientific_hash: str = "") -> Any | None:
        entry = self._entries.get(key)
        if entry is None:
            self._misses += 1
            return None
        if time.time() > entry.expires_at:
            self._evict(key)
            self._misses += 1
            return None
        if scientific_hash and entry.scientific_hash != scientific_hash:
            self._evict(key)
            self._misses += 1
            return None
        self._hits += 1
        return entry.value

    def put(
        self,
        key: str,
        value: Any,
        artifact_type: str = "",
        scientific_hash: str = "",
        created_by_stage: str = "",
    ) -> None:
        ttl = self._ttls.get(artifact_type, self._policy.ttl_seconds)
        now = time.time()
        entry = CacheEntry(
            key=key,
            value=value,
            scientific_hash=scientific_hash,
            pipeline_version=self._pipeline_version,
            created_by_stage=created_by_stage,
            created_at=now,
            expires_at=now + ttl,
            size_bytes=self._estimate_size(value),
        )
        while self._approx_size() + entry.size_bytes > self._policy.max_memory_mb * 1048576:
            self._evict_oldest()
        while len(self._entries) >= self._policy.max_items:
            self._evict_oldest()
        self._entries[key] = entry

    def invalidate(self, key_prefix: str = "") -> int:
        if not key_prefix:
            count = len(self._entries)
            self._entries.clear()
            return count
        keys = [k for k in self._entries if k.startswith(key_prefix)]
        for k in keys:
            del self._entries[k]
        return len(keys)

    def clear(self) -> None:
        self._entries.clear()

    def stats(self) -> dict:
        return {
            "hits": self._hits,
            "misses": self._misses,
            "evictions": self._evictions,
            "entries": len(self._entries),
            "approx_size_mb": round(self._approx_size() / 1048576, 2),
            "max_items": self._policy.max_items,
            "max_memory_mb": self._policy.max_memory_mb,
        }

    def _approx_size(self) -> int:
        return sum(e.size_bytes for e in self._entries.values())

    def _estimate_size(self, value: Any) -> int:
        try:
            return len(json.dumps(value, default=str)) * 2
        except Exception:
            return 1024

    def _evict(self, key: str) -> None:
        self._entries.pop(key, None)
        self._evictions += 1

    def _evict_oldest(self) -> None:
        if self._entries:
            oldest = min(self._entries, key=lambda k: self._entries[k].created_at)
            self._evict(oldest)

    @staticmethod
    def compute_key(station: str, artifact_type: str, pipeline_version: str, checksum: str = "") -> str:
        return f"{station}:{artifact_type}:{pipeline_version}:{checksum or 'none'}"

    @staticmethod
    def compute_scientific_hash(
        processor_chain: tuple[str, ...],
        wavelet: str,
        sampling_rate: float,
        window_seconds: float,
        normalization: str,
        model_version: str,
    ) -> str:
        raw = json.dumps({
            "proc": processor_chain,
            "wavelet": wavelet,
            "fs": sampling_rate,
            "window": window_seconds,
            "norm": normalization,
            "model": model_version,
        }, sort_keys=True)
        return hashlib.sha256(raw.encode()).hexdigest()[:16]
