"""
Solver-agnostic types for Module M10.

The domain talks to solvers only through these types and the interfaces in
``factory``, so the solver can change (deterministic graph search, OR-Tools,
a metaheuristic) without the service layer changing - the "typed interface"
E10-S1 asks for. Nothing here imports a solver library.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

EARTH_RADIUS_KM = 6371.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


# --- Intermodal routing (E10-S1) --------------------------------------------
@dataclass
class NetworkLeg:
    leg_id: str
    from_node: str
    to_node: str
    mode: str
    cost: float
    transit_hours: float
    reliability: float           # 0..1
    capacity_units: Optional[int] = None
    carrier: Optional[str] = None
    service_name: Optional[str] = None


@dataclass
class RoutePath:
    legs: list[NetworkLeg]
    total_cost: float
    total_transit_hours: float
    reliability_score: float     # product of leg reliabilities

    def node_sequence(self) -> list[str]:
        if not self.legs:
            return []
        seq = [self.legs[0].from_node]
        seq += [leg.to_node for leg in self.legs]
        return seq


class RouteGraph:
    """Directed multigraph of network legs, filtered to what a plan may use."""

    def __init__(self, legs: list[NetworkLeg]):
        self.legs = legs
        self.adj: dict[str, list[NetworkLeg]] = {}
        for leg in legs:
            self.adj.setdefault(leg.from_node, []).append(leg)
        # Normalisation ranges for the balanced objective.
        costs = [l.cost for l in legs] or [0.0]
        times = [l.transit_hours for l in legs] or [0.0]
        self._cost_min, self._cost_max = min(costs), max(costs)
        self._time_min, self._time_max = min(times), max(times)

    def norm_cost(self, v: float) -> float:
        return 0.0 if self._cost_max == self._cost_min else (v - self._cost_min) / (self._cost_max - self._cost_min)

    def norm_time(self, v: float) -> float:
        return 0.0 if self._time_max == self._time_min else (v - self._time_min) / (self._time_max - self._time_min)


# --- Vehicle routing (E10-S2) -----------------------------------------------
@dataclass
class VrpStop:
    node_id: str
    lat: float
    lon: float
    demand: int = 0
    tw_start_min: float = 0.0        # minutes from window start
    tw_end_min: float = 1e9
    service_min: float = 0.0
    ref: Optional[str] = None


@dataclass
class VrpVehicle:
    vehicle_ref: str
    capacity: int
    max_hours: float = 12.0
    driver_ref: Optional[str] = None


@dataclass
class VrpRoute:
    vehicle_ref: str
    driver_ref: Optional[str]
    stops: list[dict] = field(default_factory=list)   # [{node_id, lat, lon, eta_min, demand, tw_start, tw_end}]
    total_distance_km: float = 0.0
    total_time_hours: float = 0.0


@dataclass
class VrpResult:
    routes: list[VrpRoute]
    solver: str
    unassigned: list[str] = field(default_factory=list)


DEFAULT_ROAD_SPEED_KMPH = 40.0


def travel_minutes(a: VrpStop, b: VrpStop, speed_kmph: float = DEFAULT_ROAD_SPEED_KMPH) -> float:
    return haversine_km(a.lat, a.lon, b.lat, b.lon) / max(speed_kmph, 1.0) * 60.0
