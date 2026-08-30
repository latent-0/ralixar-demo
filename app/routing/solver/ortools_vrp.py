"""
OR-Tools VRP-with-time-windows solver (E10-S2) - the primary solver named in the
sheet (A-29). Imported lazily; if OR-Tools is not installed the factory falls back
to the deterministic heuristic solver, so this file is never a hard dependency.
"""
from __future__ import annotations

from app.routing.solver.base import VrpStop, VrpVehicle, VrpRoute, VrpResult, travel_minutes, haversine_km, DEFAULT_ROAD_SPEED_KMPH


class OrToolsVrpSolver:
    def name(self) -> str:
        return "ortools-vrptw"

    def solve(self, depot: VrpStop, stops: list[VrpStop], vehicles: list[VrpVehicle],
              speed_kmph: float = DEFAULT_ROAD_SPEED_KMPH) -> VrpResult:
        from ortools.constraint_solver import pywrapcp, routing_enums_pb2

        locations = [depot] + stops
        n = len(locations)
        n_vehicles = len(vehicles)
        horizon = int(max((v.max_hours for v in vehicles), default=12) * 60)

        # Integer minute matrices.
        time_matrix = [[0] * n for _ in range(n)]
        for i in range(n):
            for j in range(n):
                if i != j:
                    time_matrix[i][j] = int(round(travel_minutes(locations[i], locations[j], speed_kmph)))
        service = [0] + [int(round(s.service_min)) for s in stops]
        demands = [0] + [int(s.demand) for s in stops]
        capacities = [int(v.capacity) for v in vehicles]

        manager = pywrapcp.RoutingIndexManager(n, n_vehicles, 0)
        routing = pywrapcp.RoutingModel(manager)

        def time_cb(from_index, to_index):
            i = manager.IndexToNode(from_index)
            j = manager.IndexToNode(to_index)
            return time_matrix[i][j] + service[i]

        transit_idx = routing.RegisterTransitCallback(time_cb)
        routing.SetArcCostEvaluatorOfAllVehicles(transit_idx)

        routing.AddDimension(transit_idx, horizon, horizon, False, "Time")
        time_dim = routing.GetDimensionOrDie("Time")
        # Time windows per node (skip depot -> [0, horizon]).
        for node in range(1, n):
            s = stops[node - 1]
            start = int(max(0, min(s.tw_start_min, horizon)))
            end = int(max(start, min(s.tw_end_min, horizon)))
            index = manager.NodeToIndex(node)
            time_dim.CumulVar(index).SetRange(start, end)
        for v in range(n_vehicles):
            time_dim.CumulVar(routing.Start(v)).SetRange(0, horizon)

        def demand_cb(from_index):
            return demands[manager.IndexToNode(from_index)]

        demand_idx = routing.RegisterUnaryTransitCallback(demand_cb)
        routing.AddDimensionWithVehicleCapacity(demand_idx, 0, capacities, True, "Capacity")

        # Allow dropping a stop (large penalty) so an over-constrained problem still solves.
        penalty = 10 ** 7
        for node in range(1, n):
            routing.AddDisjunction([manager.NodeToIndex(node)], penalty)

        params = pywrapcp.DefaultRoutingSearchParameters()
        params.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
        params.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
        params.time_limit.FromSeconds(5)

        solution = routing.SolveWithParameters(params)
        if solution is None:
            return VrpResult(routes=[], solver=self.name(), unassigned=[s.node_id for s in stops])

        routes: list[VrpRoute] = []
        assigned: set[int] = set()
        for v in range(n_vehicles):
            index = routing.Start(v)
            veh = vehicles[v]
            ordered: list[dict] = []
            total_km = 0.0
            prev_node = 0
            while not routing.IsEnd(index):
                node = manager.IndexToNode(index)
                if node != 0:
                    s = stops[node - 1]
                    arrival = solution.Value(time_dim.CumulVar(index))
                    ordered.append({"node_id": s.node_id, "lat": s.lat, "lon": s.lon, "demand": s.demand,
                                    "tw_start": s.tw_start_min, "tw_end": s.tw_end_min, "eta_min": float(arrival), "ref": s.ref})
                    total_km += haversine_km(locations[prev_node].lat, locations[prev_node].lon, s.lat, s.lon)
                    assigned.add(node)
                    prev_node = node
                index = solution.Value(routing.NextVar(index))
            if not ordered:
                continue
            end_time = solution.Value(time_dim.CumulVar(routing.End(v)))
            total_km += haversine_km(locations[prev_node].lat, locations[prev_node].lon, depot.lat, depot.lon)
            routes.append(VrpRoute(
                vehicle_ref=veh.vehicle_ref, driver_ref=veh.driver_ref, stops=ordered,
                total_distance_km=round(total_km, 2), total_time_hours=round(end_time / 60.0, 2),
            ))

        unassigned = [stops[node - 1].node_id for node in range(1, n) if node not in assigned]
        return VrpResult(routes=routes, solver=self.name(), unassigned=unassigned)
