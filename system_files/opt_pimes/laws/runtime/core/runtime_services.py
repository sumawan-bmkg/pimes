"""
Service protocol + strongly-typed RuntimeServices container.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


class Service(Protocol):
    """Contract for all lifecycle-managed services."""
    def initialize(self) -> None:
        ...
    def health(self) -> dict:
        ...
    def shutdown(self) -> None:
        ...


@dataclass
class RuntimeServices:
    """Strongly-typed service container.  No string locator pattern.

    Every field typed.  Scheduler accesses via .logger, not .get('logger').
    """
    logger: Service | None = None
    cache: Service | None = None
    database: Service | None = None
    repository: Service | None = None
    model_loader: Service | None = None
    metrics: Service | None = None
    notifier: Service | None = None
    plugin_registry: Service | None = None
    artifact_registry: Service | None = None
    stage_registry: Service | None = None
    event_bus: Service | None = None

    def all_services(self) -> list[Service]:
        """Return all non-None services for lifecycle management."""
        return [
            s for s in (
                self.logger, self.cache, self.database, self.repository,
                self.model_loader, self.metrics, self.notifier,
                self.plugin_registry, self.artifact_registry, self.stage_registry,
                self.event_bus,
            )
            if s is not None
        ]

    def initialize_all(self) -> None:
        """Initialize all services in dependency order."""
        for svc in self.all_services():
            svc.initialize()

    def health_all(self) -> dict:
        """Collect health from all services."""
        result = {}
        for svc in self.all_services():
            try:
                h = svc.health()
                name = getattr(svc, 'name', type(svc).__name__)
                result[name] = h
            except Exception:
                result[type(svc).__name__] = {'error': 'unhealthy'}
        return result

    def shutdown_all(self) -> None:
        """Shutdown all services in reverse order."""
        for svc in reversed(self.all_services()):
            try:
                svc.shutdown()
            except Exception:
                pass
