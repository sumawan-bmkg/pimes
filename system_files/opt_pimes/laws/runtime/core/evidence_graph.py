"""
EvidenceGraph — spatial-temporal graph between evidence nodes.

Stores distances, correlations, temporal lags, physics affinity.
FusionStrategy can use graph for advanced scoring.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Edge:
    """Edge between two evidence stations."""
    source: str = ""
    target: str = ""
    distance_km: float = 0.0
    correlation: float = 0.0
    temporal_lag_seconds: float = 0.0
    physics_affinity: float = 1.0
    weight: float = 1.0


@dataclass
class EvidenceGraph:
    """Spatial-temporal graph connecting evidence nodes.

    Built from Evidence list + station metadata.
    Used by advanced fusion strategies (spatial, graph, ST-LAF).
    """
    nodes: list[str] = field(default_factory=list)
    edges: list[Edge] = field(default_factory=list)
    adjacency: dict = field(default_factory=dict)  # station → list[neighbor]

    def to_dict(self) -> dict:
        return {
            "nodes": self.nodes,
            "edges": [{"source": e.source, "target": e.target,
                       "distance": e.distance_km, "weight": e.weight}
                      for e in self.edges],
            "adjacency": {k: list(v) for k, v in self.adjacency.items()},
        }


class EvidenceGraphBuilder:
    """Build EvidenceGraph from Evidence list."""

    def build(
        self,
        evidence_list: list,
        station_coords: dict[str, tuple[float, float]] | None = None,
    ) -> EvidenceGraph:
        """Build graph connecting all evidence."""
        nodes = [e.station_code for e in evidence_list]
        edges: list[Edge] = []
        adj: dict = {}

        coords = station_coords or {}

        for i, e1 in enumerate(evidence_list):
            for e2 in evidence_list[i + 1:]:
                # Initialize adjacency for both
                if e1.station_code not in adj:
                    adj[e1.station_code] = []
                if e2.station_code not in adj:
                    adj[e2.station_code] = []
                dist = self._compute_distance(
                    e1.latitude or coords.get(e1.station_code, (0, 0))[0],
                    e1.longitude or coords.get(e1.station_code, (0, 0))[1],
                    e2.latitude or coords.get(e2.station_code, (0, 0))[0],
                    e2.longitude or coords.get(e2.station_code, (0, 0))[1],
                )

                edge = Edge(
                    source=e1.station_code,
                    target=e2.station_code,
                    distance_km=dist,
                    weight=max(0.1, 1.0 - dist / 1000.0),
                )
                edges.append(edge)
                adj[e1.station_code].append(e2.station_code)
                adj[e2.station_code].append(e1.station_code)

        return EvidenceGraph(nodes=nodes, edges=edges, adjacency=adj)

    @staticmethod
    def _compute_distance(
        lat1: float, lon1: float, lat2: float, lon2: float
    ) -> float:
        """Haversine distance in km."""
        if not lat1 or not lon1 or not lat2 or not lon2:
            return 0.0
        R = 6371.0
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * \
            math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return R * c
