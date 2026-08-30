"""
Solver selection for Module M10 (the pluggable seam E10-S1 requires).

Route optimisation uses the deterministic graph solver (a deterministic solver, as
the story specifies). VRP uses OR-Tools when installed (the primary named in A-29)
and transparently falls back to the deterministic heuristic solver otherwise, so a
box without OR-Tools still produces a plan.
"""
from __future__ import annotations

from loguru import logger

from app.routing.solver.graph import GraphRouteSolver
from app.routing.solver.vrp_solver import HeuristicVrpSolver


def get_route_solver():
    """Intermodal route optimiser (deterministic graph search)."""
    return GraphRouteSolver()


def get_vrp_solver():
    """VRP solver: OR-Tools primary, deterministic heuristic fallback."""
    try:
        from app.routing.solver.ortools_vrp import OrToolsVrpSolver
        # Touch the import path so a missing native lib fails here, not mid-request.
        import ortools  # noqa: F401
        return OrToolsVrpSolver()
    except Exception as e:
        logger.warning(f"OR-Tools unavailable ({e}); using deterministic VRP heuristic.")
        return HeuristicVrpSolver()
