"""
Guarded dynamic re-routing (E10-S3 / R-1003).

Given the current route and a disruption signal, build an alternative-route PROPOSAL
that states what changed, what it costs, what it saves and what it risks. Two hard
guarantees, both architectural rather than preference:

  * No autonomous execution. This module only ever produces a proposal; applying it
    requires explicit human approval in the service layer.
  * Distribution check. A disruption outside the known, handled set is flagged
    ``out_of_distribution`` so the caller stays on the deterministic rule-based path
    rather than trusting a learned policy off its training distribution.

The shipped path is deterministic rule-based re-optimisation. A learned RL policy is
a future option recorded in ``policy_source`` - never the unsupervised default.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from app.routing.solver.base import NetworkLeg, RouteGraph, RoutePath
from app.routing.solver.graph import GraphRouteSolver

KNOWN_DISRUPTIONS = {"CONGESTION", "CLOSURE", "STRIKE", "WEATHER"}


@dataclass
class RerouteProposalResult:
    proposed: Optional[RoutePath]
    delta_cost: Optional[float]
    delta_transit_hours: Optional[float]
    what_changed: str
    risk_note: str
    out_of_distribution: bool
    policy_source: str = "RULE_BASED"


def _affected(leg: NetworkLeg, affected_leg_ids: set[str], affected_nodes: set[str]) -> bool:
    return leg.leg_id in affected_leg_ids or leg.from_node in affected_nodes or leg.to_node in affected_nodes


def build_proposal(all_legs: list[NetworkLeg], origin: str, dest: str,
                   current: RoutePath, disruption: dict) -> RerouteProposalResult:
    dtype = (disruption.get("type") or "OTHER").upper()
    affected_leg_ids = set(disruption.get("affected_leg_ids") or [])
    affected_nodes = set(disruption.get("affected_node_ids") or [])
    ood = dtype not in KNOWN_DISRUPTIONS

    # Deterministic rule: remove the disrupted legs/nodes and re-optimise (balanced).
    remaining = [l for l in all_legs if not _affected(l, affected_leg_ids, affected_nodes)]
    solver = GraphRouteSolver()
    proposed = solver.solve_one(RouteGraph(remaining), origin, dest, "balanced")

    if proposed is None:
        return RerouteProposalResult(
            proposed=None, delta_cost=None, delta_transit_hours=None,
            what_changed=f"{dtype} disruption removes the current route with no viable alternative on the known network.",
            risk_note="No alternative route found - manual intervention required.",
            out_of_distribution=ood,
        )

    delta_cost = round(proposed.total_cost - current.total_cost, 2)
    delta_time = round(proposed.total_transit_hours - current.total_transit_hours, 2)
    changed_from = [l.leg_id for l in current.legs]
    changed_to = [l.leg_id for l in proposed.legs]

    cost_phrase = f"costs {abs(delta_cost)} more" if delta_cost > 0 else f"saves {abs(delta_cost)}"
    time_phrase = f"adds {abs(delta_time)}h" if delta_time > 0 else f"saves {abs(delta_time)}h"
    what_changed = (f"{dtype} disruption. Reroute from legs {changed_from} to {changed_to}; "
                    f"{cost_phrase}, {time_phrase}.")
    risk_note = ("Reliability moves from "
                 f"{round(current.reliability_score, 3)} to {round(proposed.reliability_score, 3)}."
                 + (" Disruption type is outside the handled set - treat with extra caution." if ood else ""))

    return RerouteProposalResult(
        proposed=proposed, delta_cost=delta_cost, delta_transit_hours=delta_time,
        what_changed=what_changed, risk_note=risk_note, out_of_distribution=ood,
    )
