"""
PluginManifestLoader — dynamic plugin loading from YAML manifest.

Loads, validates, checks version compatibility,
resolves environment overrides, builds PluginGraph,
instantiates, registers, and initializes.
"""
from __future__ import annotations

import importlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from core.plugin import Plugin, PluginType
from core.plugin_graph import PluginGraph

import yaml


class PluginManifestError(Exception):
    """Raised when manifest loading or validation fails."""


@dataclass
class PluginManifestLoader:
    """Load, validate, and register plugins from YAML manifest.

    Lifecycle:
        1. load(path) → dict
        2. validate(manifest) → check deps, version compat
        3. build_graph(manifest) → PluginGraph
        4. register(manifest, registry, env) → instantiate + register
    """

    runtime_version: str = "1.0"

    def load_manifest(self, path: str) -> dict:
        """Load YAML manifest to dict."""
        raw = Path(path).read_text(encoding="utf-8")
        data = yaml.safe_load(raw)
        if not isinstance(data, dict):
            raise PluginManifestError("manifest is not a valid YAML dict")
        return data

    def load_into_registry(
        self,
        path: str,
        registry: Any,
        env: str = "default",
    ) -> dict:
        """Full pipeline: load → validate → graph → register → initialize.

        Returns features dict from manifest.
        """
        raw = self.load_manifest(path)
        manifest = self._extract_plugins(raw)
        features = raw.get("features", {})

        # Apply environment overrides
        manifest = self._apply_environments(manifest, env)

        # Validate
        errors = self._validate(manifest)
        if errors:
            raise PluginManifestError("manifest validation failed:\n  " + "\n  ".join(errors))

        # Build and check graph
        graph = self._build_graph(manifest)
        cycles = graph.detect_cycles()
        if cycles:
            raise PluginManifestError(f"circular dependency: {cycles}")

        # Register in topo order
        ordered = graph.ordered()
        registered = []
        for pid in ordered:
            entry = graph.nodes.get(pid)
            if entry is None or not entry.get("enabled", True):
                continue
            plugin = self._instantiate(entry)
            if plugin is None:
                continue
            if not isinstance(plugin, Plugin):
                print(f"  [warn] {pid}: class {entry.get('class','')} does not implement Plugin ABC, skipping")
                continue
            registry.register(plugin)
            if entry.get("lifecycle", {}).get("initialize", True):
                try:
                    plugin.initialize()
                except Exception as e:
                    raise PluginManifestError(f"init failed for {pid}: {e}")
            registered.append(pid)

        # Apply feature flags to registry
        if hasattr(registry, "_features"):
            registry._features = features

        return {"registered": registered, "features": features}

    def _extract_plugins(self, raw: dict) -> list[dict]:
        """Extract plugin entries from YAML dict."""
        plugins = raw.get("plugins", [])
        if not isinstance(plugins, list):
            return []
        return [p for p in plugins if isinstance(p, dict) and "id" in p]

    def _apply_environments(self, plugins: list[dict], env: str) -> list[dict]:
        """Apply environment-specific overrides (enabled/disabled)."""
        result = []
        for p in plugins:
            envs = p.get("environments", {})
            env_config = envs.get(env, envs.get("default", {}))
            if env_config.get("enabled") is False:
                p["enabled"] = False
            elif env_config.get("enabled") is True:
                p["enabled"] = True
            result.append(p)
        return result

    def _validate(self, plugins: list[dict]) -> list[str]:
        """Validate: required deps exist and are enabled, version compat."""
        errors: list[str] = []
        ids = {p["id"]: p for p in plugins}

        for p in plugins:
            pid = p.get("id", "?")

            # Required deps must exist and be enabled
            deps = p.get("dependencies", {})
            if isinstance(deps, dict):
                for dep in deps.get("requires", []):
                    if dep not in ids:
                        errors.append(f"{pid}: required dependency '{dep}' not found")
                    elif not ids[dep].get("enabled", True):
                        errors.append(f"{pid}: required dependency '{dep}' is disabled")

            # Version compatibility
            req = p.get("requires", {})
            if isinstance(req, dict):
                ver = req.get("runtime", "")
                if ver and not self._check_version(self.runtime_version, ver):
                    errors.append(f"{pid}: runtime {self.runtime_version} < {ver}")

        return errors

    def _build_graph(self, plugins: list[dict]) -> PluginGraph:
        """Build dependency graph from plugin manifest entries."""
        graph = PluginGraph()
        id_set = {p["id"] for p in plugins if "id" in p}
        for p in plugins:
            pid = p.get("id", "")
            if pid:
                graph.add_node(pid, p)
                deps = p.get("dependencies", {})
                if isinstance(deps, dict):
                    for dep in deps.get("requires", []):
                        if dep in id_set:
                            graph.add_edge(pid, dep)
        return graph

    def _instantiate(self, entry: dict) -> Plugin | None:
        """Dynamically import module, instantiate class."""
        module_name = entry.get("module", "")
        class_name = entry.get("class", "")
        if not module_name or not class_name:
            return None
        try:
            mod = importlib.import_module(module_name)
            cls = getattr(mod, class_name)
            config = entry.get("configuration", {})
            if isinstance(config, dict) and config:
                try:
                    return cls(**config)
                except TypeError:
                    return cls()
            else:
                return cls()
        except Exception:
            return None

    @staticmethod
    def _check_version(current: str, requirement: str) -> bool:
        """Simple version comparison: '>=1.2'."""
        if not requirement:
            return True
        req = requirement.strip()
        try:
            parts = current.split(".")
            cur = float(parts[0] + "." + (parts[1] if len(parts) > 1 else "0"))
            if req.startswith(">="):
                req_ver = float(req[2:].strip())
                return cur >= req_ver
            elif req.startswith(">"):
                req_ver = float(req[1:].strip())
                return cur > req_ver
            elif req.startswith("<="):
                req_ver = float(req[2:].strip())
                return cur <= req_ver
            elif req.startswith("<"):
                req_ver = float(req[1:].strip())
                return cur < req_ver
            elif req.startswith("=="):
                req_ver = float(req[2:].strip())
                return cur == req_ver
            else:
                return float(req) <= cur
        except (ValueError, IndexError):
            return True
