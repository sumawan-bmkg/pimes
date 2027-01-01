"""
PluginRegistry — dynamic plugin registry.

No singletons.  No globals.  Dependency-injected.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from core.plugin import Plugin, PluginType


@dataclass
class PluginRegistry:
    """Registry for all plugins.  register() accepts only Plugin instances."""

    _plugins: dict[PluginType, dict[str, Plugin]] = field(default_factory=dict)

    def register(self, plugin: Plugin) -> None:
        """Register a Plugin instance."""
        if not isinstance(plugin, Plugin):
            raise TypeError(f"expected Plugin, got {type(plugin).__name__}")
        ptype = plugin.plugin_type
        if ptype not in self._plugins:
            self._plugins[ptype] = {}
        self._plugins[ptype][plugin.plugin_name] = plugin

    def unregister(self, ptype: PluginType, name: str) -> None:
        """Remove a plugin."""
        if ptype in self._plugins and name in self._plugins[ptype]:
            del self._plugins[ptype][name]

    def get(self, ptype: PluginType, name: str) -> Plugin | None:
        """Get plugin by type and name."""
        return self._plugins.get(ptype, {}).get(name)

    def list(self, ptype: PluginType) -> list[Plugin]:
        """List all plugins of a type, sorted by priority."""
        return sorted(self._plugins.get(ptype, {}).values(), key=lambda p: p.priority)

    def all(self, ptype: PluginType) -> dict[str, Plugin]:
        """Get raw dict of all plugins of a type."""
        return dict(self._plugins.get(ptype, {}))

    def clear(self, ptype: PluginType | None = None) -> None:
        """Clear plugins of one type, or all."""
        if ptype:
            self._plugins.pop(ptype, None)
        else:
            self._plugins.clear()

    def validate(self) -> list[str]:
        """Validate all registered plugins.  Returns list of errors."""
        errors: list[str] = []
        for ptype, plugins in self._plugins.items():
            for name, plugin in plugins.items():
                if not isinstance(plugin, Plugin):
                    errors.append(f"{ptype.name}/{name}: not a Plugin")
                try:
                    _ = plugin.plugin_type
                except Exception as e:
                    errors.append(f"{ptype.name}/{name}: {e}")
        return errors

    @property
    def count(self) -> int:
        return sum(len(v) for v in self._plugins.values())
