"""
PluginGraph — directed graph of plugin dependencies with topological sort.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Any


@dataclass
class PluginGraph:
    """Directed dependency graph of plugins with cycle detection."""
    nodes: dict[str, dict] = field(default_factory=dict)  # id → plugin entry
    edges: list[tuple[str, str]] = field(default_factory=list)  # (source, target) = source depends on target

    def add_node(self, plugin_id: str, data: dict) -> None:
        self.nodes[plugin_id] = data

    def add_edge(self, source: str, target: str) -> None:
        self.edges.append((source, target))

    def ordered(self) -> list[str]:
        """Topological sort.  First = no dependencies, last = most dependent."""
        in_deg: dict[str, int] = {n: 0 for n in self.nodes}
        adj: dict[str, list[str]] = {n: [] for n in self.nodes}
        for src, tgt in self.edges:
            if src in adj and tgt in adj:
                adj[tgt].append(src)
                in_deg[src] = in_deg.get(src, 0) + 1

        q = deque([n for n, d in in_deg.items() if d == 0])
        result: list[str] = []
        while q:
            n = q.popleft()
            result.append(n)
            for m in adj.get(n, []):
                in_deg[m] -= 1
                if in_deg[m] == 0:
                    q.append(m)

        remaining = [n for n in self.nodes if n not in result]
        result.extend(remaining)
        return result

    def detect_cycles(self) -> list[list[str]]:
        """Return list of cycles.  Empty = no cycles."""
        WHITE, GRAY, BLACK = 0, 1, 2
        color = {n: WHITE for n in self.nodes}
        adj = {n: [] for n in self.nodes}
        for src, tgt in self.edges:
            if src in adj:
                adj[src].append(tgt)

        cycles: list[list[str]] = []
        path: list[str] = []

        def dfs(u: str) -> None:
            color[u] = GRAY
            path.append(u)
            for v in adj.get(u, []):
                if color[v] == GRAY:
                    cycles.append(path[path.index(v):] + [v])
                elif color[v] == WHITE:
                    dfs(v)
            path.pop()
            color[u] = BLACK

        for n in self.nodes:
            if color[n] == WHITE:
                dfs(n)
        return cycles

    def has_cycle(self) -> bool:
        return len(self.detect_cycles()) > 0
