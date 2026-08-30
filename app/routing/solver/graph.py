"""
Deterministic multi-objective shortest-path solver for intermodal routing (E10-S1).

Dijkstra run once per objective (cheapest / fastest / most-reliable / balanced) over
the network graph, returning up to four *distinct* routes. Deterministic by design -
the story is explicit that this is a solver, not a learned policy. Kept dependency
-free; it is the shipped default behind the pluggable solver interface, and it is
also the fallback whenever an OR-Tools-based solver is not installed.
"""
from __future__ import annotations

import heapq
import math
from typing import Callable, Optional

from app.routing.solver.base import RouteGraph, NetworkLeg, RoutePath

_BALANCED_WEIGHTS = (1 / 3, 1 / 3, 1 / 3)   # cost, time, unreliability


def _leg_weight(objective: str, graph: RouteGraph) -> Callable[[NetworkLeg], float]:
    if objective == "cost":
        return lambda l: float(l.cost)
    if objective == "time":
        return lambda l: float(l.transit_hours)
    if objective == "reliability":
        # maximise product(reliability) == minimise sum(-ln reliability)
        return lambda l: -math.log(max(float(l.reliability), 1e-6))
    if objective == "balanced":
        wc, wt, wr = _BALANCED_WEIGHTS
        return lambda l: (
            wc * graph.norm_cost(float(l.cost))
            + wt * graph.norm_time(float(l.transit_hours))
            + wr * (1.0 - float(l.reliability))
        )
    raise ValueError(f"Unknown objective '{objective}'")


def _dijkstra(graph: RouteGraph, origin: str, dest: str, weight) -> Optional[list[NetworkLeg]]:
    """Least-weight path origin->dest as a list of legs, or None if unreachable."""
    dist: dict[str, float] = {origin: 0.0}
    prev: dict[str, tuple[str, NetworkLeg]] = {}
    pq: list[tuple[float, str]] = [(0.0, origin)]
    visited: set[str] = set()

    while pq:
        d, node = heapq.heappop(pq)
        if node in visited:
            continue
        visited.add(node)
        if node == dest:
            break
        for leg in graph.adj.get(node, []):
            nd = d + weight(leg)
            if nd < dist.get(leg.to_node, float("inf")):
                dist[leg.to_node] = nd
                prev[leg.to_node] = (node, leg)
                heapq.heappush(pq, (nd, leg.to_node))

    if dest not in dist:
        return None
    # reconstruct
    path: list[NetworkLeg] = []
    cur = dest
    while cur != origin:
        if cur not in prev:
            return None
        pnode, leg = prev[cur]
        path.append(leg)
        cur = pnode
    path.reverse()
    return path


def _summarise(legs: list[NetworkLeg]) -> RoutePath:
    total_cost = sum(float(l.cost) for l in legs)
    total_hours = sum(float(l.transit_hours) for l in legs)
    reliability = 1.0
    for l in legs:
        reliability *= float(l.reliability)
    return RoutePath(legs=legs, total_cost=total_cost, total_transit_hours=total_hours, reliability_score=reliability)


class GraphRouteSolver:
    """Deterministic solver. name() reports the engine for auditability."""

    def name(self) -> str:
        return "deterministic-graph-dijkstra"

    def solve_one(self, graph: RouteGraph, origin: str, dest: str, objective: str) -> Optional[RoutePath]:
        legs = _dijkstra(graph, origin, dest, _leg_weight(objective, graph))
        return _summarise(legs) if legs is not None else None

    def solve_options(self, graph: RouteGraph, origin: str, dest: str) -> dict[str, RoutePath]:
        """Return distinct routes keyed by option type (CHEAPEST/FASTEST/RELIABLE/BALANCED)."""
        objectives = {"CHEAPEST": "cost", "FASTEST": "time", "RELIABLE": "reliability", "BALANCED": "balanced"}
        found: dict[str, RoutePath] = {}
        seen_signatures: dict[tuple, str] = {}
        for label, obj in objectives.items():
            path = self.solve_one(graph, origin, dest, obj)
            if path is None:
                continue
            sig = tuple(l.leg_id for l in path.legs)
            if sig in seen_signatures:
                continue  # identical route already offered under another objective
            seen_signatures[sig] = label
            found[label] = path
        return found
