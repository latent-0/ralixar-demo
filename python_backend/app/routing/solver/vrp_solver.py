"""
Deterministic VRP-with-time-windows solver (E10-S2) - the manual/heuristic fallback.

Nearest-neighbour construction that respects capacity, time windows and driver hours,
improved by a feasibility-preserving 2-opt. This is the fallback the story asks for
("deterministic solver with a manual planning fallback"); the OR-Tools adapter is the
primary when the library is present. Dependency-free.
"""
from __future__ import annotations

from app.routing.solver.base import VrpStop, VrpVehicle, VrpRoute, VrpResult, travel_minutes, haversine_km, DEFAULT_ROAD_SPEED_KMPH


def _simulate(depot: VrpStop, ordered: list[VrpStop], max_hours: float, speed: float):
    """Return (feasible, total_minutes, total_km, etas[min]) for depot->ordered->depot."""
    t = 0.0
    km = 0.0
    etas: list[float] = []
    cur = depot
    for stop in ordered:
        leg_min = travel_minutes(cur, stop, speed)
        km += haversine_km(cur.lat, cur.lon, stop.lat, stop.lon)
        arrival = t + leg_min
        start = max(arrival, stop.tw_start_min)
        if start > stop.tw_end_min:
            return False, 0.0, 0.0, []
        etas.append(arrival)
        t = start + stop.service_min
        cur = stop
    # return to depot
    t += travel_minutes(cur, depot, speed)
    km += haversine_km(cur.lat, cur.lon, depot.lat, depot.lon)
    if t > max_hours * 60.0:
        return False, 0.0, 0.0, []
    return True, t, km, etas


def _two_opt(depot: VrpStop, route: list[VrpStop], max_hours: float, speed: float) -> list[VrpStop]:
    best = route[:]
    ok, best_t, _, _ = _simulate(depot, best, max_hours, speed)
    if not ok:
        return best
    improved = True
    while improved:
        improved = False
        for i in range(len(best) - 1):
            for j in range(i + 1, len(best)):
                cand = best[:i] + best[i:j + 1][::-1] + best[j + 1:]
                ok, t, _, _ = _simulate(depot, cand, max_hours, speed)
                if ok and t + 1e-6 < best_t:
                    best, best_t = cand, t
                    improved = True
    return best


class HeuristicVrpSolver:
    def name(self) -> str:
        return "deterministic-nn-2opt"

    def solve(self, depot: VrpStop, stops: list[VrpStop], vehicles: list[VrpVehicle],
              speed_kmph: float = DEFAULT_ROAD_SPEED_KMPH) -> VrpResult:
        unassigned = list(range(len(stops)))
        routes: list[VrpRoute] = []

        for veh in sorted(vehicles, key=lambda v: v.capacity, reverse=True):
            order: list[int] = []
            load = 0
            t = 0.0
            cur = depot
            while True:
                best_idx = None
                best_arr = None
                for idx in unassigned:
                    s = stops[idx]
                    if load + s.demand > veh.capacity:
                        continue
                    arrival = t + travel_minutes(cur, s, speed_kmph)
                    start = max(arrival, s.tw_start_min)
                    if start > s.tw_end_min:
                        continue
                    # feasible only if we can still get back to depot in time
                    ret = start + s.service_min + travel_minutes(s, depot, speed_kmph)
                    if ret > veh.max_hours * 60.0:
                        continue
                    if best_arr is None or arrival < best_arr:
                        best_arr, best_idx = arrival, idx
                if best_idx is None:
                    break
                s = stops[best_idx]
                start = max(t + travel_minutes(cur, s, speed_kmph), s.tw_start_min)
                t = start + s.service_min
                load += s.demand
                cur = s
                order.append(best_idx)
                unassigned.remove(best_idx)

            if not order:
                continue
            ordered_stops = _two_opt(depot, [stops[i] for i in order], veh.max_hours, speed_kmph)
            ok, total_min, total_km, etas = _simulate(depot, ordered_stops, veh.max_hours, speed_kmph)
            routes.append(VrpRoute(
                vehicle_ref=veh.vehicle_ref,
                driver_ref=veh.driver_ref,
                stops=[
                    {"node_id": s.node_id, "lat": s.lat, "lon": s.lon, "demand": s.demand,
                     "tw_start": s.tw_start_min, "tw_end": s.tw_end_min, "eta_min": round(eta, 1), "ref": s.ref}
                    for s, eta in zip(ordered_stops, etas)
                ],
                total_distance_km=round(total_km, 2),
                total_time_hours=round(total_min / 60.0, 2),
            ))

        return VrpResult(routes=routes, solver=self.name(), unassigned=[stops[i].node_id for i in unassigned])
