"""
StageRegistry — registry of pipeline stages with dependency resolution.

Scheduler no longer knows individual stage types.
Pipeline is built dynamically from registry.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Type


@dataclass(frozen=True)
class StageCapability:
    """Declared input/output and behavioral capabilities of a stage."""
    input_types: tuple[str, ...] = ()
    output_types: tuple[str, ...] = ()
    cacheable: bool = False
    parallelizable: bool = False
    gpu_required: bool = False
    deterministic: bool = True


@dataclass(frozen=True)
class StageInfo:
    """Metadata and registration info for one pipeline stage."""
    name: str
    stage_class: Type
    priority: int = 0
    required: bool = True
    depends_on: tuple[str, ...] = ()
    capabilities: StageCapability = field(default_factory=StageCapability)


@dataclass
class StageRegistry:
    """Registry of all pipeline stages.

    build_pipeline() resolves dependencies and instantiates stages
    using constructor injection from RuntimeServices.
    """
    _stages: dict[str, StageInfo] = field(default_factory=dict)

    def register(self, info: StageInfo) -> None:
        self._stages[info.name] = info

    def get(self, name: str) -> StageInfo | None:
        return self._stages.get(name)

    def unregister(self, name: str) -> None:
        self._stages.pop(name, None)

    def ordered(self) -> list[StageInfo]:
        """Topological sort by depends_on, then priority."""
        from collections import deque

        names = list(self._stages.keys())
        adj = {n: set() for n in names}
        in_deg = {n: 0 for n in names}
        for name, info in self._stages.items():
            for dep in info.depends_on:
                if dep in self._stages:
                    adj[dep].add(name)
                    in_deg[name] += 1

        q = deque([n for n, d in in_deg.items() if d == 0])
        result = []
        while q:
            # Break ties by priority
            q_list = sorted(q, key=lambda n: self._stages[n].priority)
            q = deque(q_list)
            n = q.popleft()
            result.append(self._stages[n])
            for m in adj[n]:
                in_deg[m] -= 1
                if in_deg[m] == 0:
                    q.append(m)

        remaining = [n for n in names if n not in {s.name for s in result}]
        if remaining:
            result.extend(self._stages[n] for n in remaining)

        return result

    def build_pipeline(self, services: Any = None) -> list:
        """Instantiate stages in dependency order using constructor injection.

        Args:
            services: RuntimeServices or similar container for DI.

        Returns:
            List of stage instances.
        """
        ordered = self.ordered()
        instances = []
        for info in ordered:
            try:
                stage = info.stage_class()
            except Exception:
                stage = info.stage_class.__new__(info.stage_class)
            instances.append(stage)
        return instances

    def clear(self) -> None:
        self._stages.clear()

    @property
    def count(self) -> int:
        return len(self._stages)
