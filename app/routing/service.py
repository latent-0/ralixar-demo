"""
Module M10 (Routing & Transportation Planning) orchestration.

Ties the four E10 stories together: intermodal route optimisation (S1), drayage VRP
(S2), guarded dynamic re-routing (S3) and slot/appointment booking (S4). Solver logic
lives in ``solver/`` and ``reroute.py``; this layer handles ownership checks,
persistence and the state transitions (chosen route, trip dispatch/acceptance,
mandatory reroute approval, slot capacity).
"""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.routing import repository as repo
from app.routing import reroute as reroute_engine
from app.routing.solver.base import NetworkLeg, RouteGraph, RoutePath, VrpStop, VrpVehicle
from app.routing.solver.graph import GraphRouteSolver
from app.routing.solver import factory
from app.routing.schemas import (
    TransportLegCreate, RoutingPlanCreate, ChooseRouteRequest,
    VrpPlanCreate, RerouteRequest, RerouteDecision,
    SlotInventoryCreate, SlotBookingCreate, SlotReschedule, SlotAdherenceUpdate,
)

_VALID_MODES = {"OCEAN", "AIR", "RAIL", "ROAD"}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _require_node(db: Session, node_id: UUID) -> None:
    if not repo.get_node(db, node_id):
        raise HTTPException(status_code=404, detail=f"Node {node_id} not found")


# --- serialisation helpers ---------------------------------------------------
def _leg_to_dict(l: NetworkLeg) -> dict:
    return {"leg_id": l.leg_id, "from_node": l.from_node, "to_node": l.to_node, "mode": l.mode,
            "cost": l.cost, "transit_hours": l.transit_hours, "reliability": l.reliability,
            "carrier": l.carrier, "service_name": l.service_name}


def _path_legs_json(p: RoutePath) -> list[dict]:
    return [_leg_to_dict(l) for l in p.legs]


def _rows_to_network(rows, cargo_units: int) -> list[NetworkLeg]:
    legs = []
    for r in rows:
        if r.capacity_units is not None and r.capacity_units < cargo_units:
            continue  # capacity filter
        legs.append(NetworkLeg(
            leg_id=str(r.leg_id), from_node=str(r.from_node_id), to_node=str(r.to_node_id),
            mode=r.mode, cost=float(r.cost_amount), transit_hours=float(r.transit_hours),
            reliability=float(r.reliability), capacity_units=r.capacity_units,
            carrier=r.carrier, service_name=r.service_name,
        ))
    return legs


# ============ E10-S1 : intermodal routing ============
def create_leg(db: Session, body: TransportLegCreate, tenant_id: UUID) -> object:
    if body.mode.upper() not in _VALID_MODES:
        raise HTTPException(status_code=400, detail=f"mode must be one of {sorted(_VALID_MODES)}")
    _require_node(db, body.from_node_id)
    _require_node(db, body.to_node_id)
    data = body.model_dump(exclude={"is_global"})
    data["mode"] = body.mode.upper()
    data["tenant_id"] = None if body.is_global else tenant_id
    return repo.create_leg(db, data)


def optimise_route(db: Session, body: RoutingPlanCreate, tenant_id: UUID, user_id: UUID):
    _require_node(db, body.origin_node_id)
    _require_node(db, body.dest_node_id)
    if body.allowed_modes:
        bad = {m.upper() for m in body.allowed_modes} - _VALID_MODES
        if bad:
            raise HTTPException(status_code=400, detail=f"Unknown modes: {sorted(bad)}")

    rows = repo.visible_legs(db, tenant_id, body.allowed_modes)
    network = _rows_to_network(rows, body.cargo_units)
    if not network:
        raise HTTPException(status_code=409, detail="No transport legs available for this tenant/mode/capacity.")

    graph = RouteGraph(network)
    solver = GraphRouteSolver()
    options = solver.solve_options(graph, str(body.origin_node_id), str(body.dest_node_id))
    if not options:
        raise HTTPException(status_code=409, detail="No route found between origin and destination on the available network.")

    plan = repo.create_plan(db, {
        "tenant_id": tenant_id, "shipment_id": body.shipment_id,
        "origin_node_id": body.origin_node_id, "dest_node_id": body.dest_node_id,
        "allowed_modes": [m.upper() for m in body.allowed_modes] if body.allowed_modes else None,
        "cargo_units": body.cargo_units, "objective_requested": "ALL",
        "status": "PLANNED", "created_by": user_id,
    })

    for option_type, path in options.items():
        repo.add_option(db, {
            "plan_id": plan.plan_id, "tenant_id": tenant_id, "option_type": option_type,
            "total_cost": round(path.total_cost, 2), "cost_currency": "INR",
            "total_transit_hours": round(path.total_transit_hours, 2),
            "reliability_score": round(path.reliability_score, 5),
            "legs": _path_legs_json(path),
            "basis": {"cost": round(path.total_cost, 2), "transit_hours": round(path.total_transit_hours, 2),
                      "reliability": round(path.reliability_score, 5), "leg_count": len(path.legs)},
            "assumptions": {"solver": solver.name(), "currency": "INR", "cargo_units": body.cargo_units,
                            "capacity_filtered": True, "deterministic": True},
        }, commit=False)
    db.commit()
    db.refresh(plan)
    return plan, repo.options_for_plan(db, plan.plan_id)


def choose_route(db: Session, plan_id: UUID, body: ChooseRouteRequest, tenant_id: UUID):
    plan = repo.get_plan(db, plan_id)
    if not plan or plan.tenant_id != tenant_id:
        raise HTTPException(status_code=404, detail="Routing plan not found")
    option = repo.get_option(db, body.option_id)
    if not option or option.plan_id != plan_id:
        raise HTTPException(status_code=400, detail="Option does not belong to this plan")
    plan.chosen_option_id = option.option_id
    plan.chosen_reason = body.reason
    plan.is_override = body.is_override
    plan.status = "CHOSEN"
    repo.save(db, plan)
    return plan


# ============ E10-S2 : drayage VRP ============
def _resolve_stop_coords(db: Session, node_id: UUID, lat, lon) -> tuple[float, float]:
    if lat is not None and lon is not None:
        return float(lat), float(lon)
    node = repo.get_node(db, node_id)
    if not node or node.latitude is None or node.longitude is None:
        raise HTTPException(status_code=400, detail=f"Node {node_id} has no coordinates; supply lat/lon.")
    return float(node.latitude), float(node.longitude)


def plan_vrp(db: Session, body: VrpPlanCreate, tenant_id: UUID, user_id: UUID):
    _require_node(db, body.depot_node_id)
    if not body.stops:
        raise HTTPException(status_code=400, detail="At least one stop is required.")
    if not body.fleet:
        raise HTTPException(status_code=400, detail="At least one vehicle is required.")

    d_lat, d_lon = _resolve_stop_coords(db, body.depot_node_id, None, None)
    depot = VrpStop(node_id=str(body.depot_node_id), lat=d_lat, lon=d_lon)
    stops = []
    for s in body.stops:
        lat, lon = _resolve_stop_coords(db, s.node_id, s.lat, s.lon)
        stops.append(VrpStop(node_id=str(s.node_id), lat=lat, lon=lon, demand=s.demand,
                             tw_start_min=s.tw_start_min, tw_end_min=s.tw_end_min,
                             service_min=s.service_min, ref=s.ref))
    vehicles = [VrpVehicle(vehicle_ref=v.vehicle_ref, capacity=v.capacity, max_hours=v.max_hours,
                           driver_ref=v.driver_ref) for v in body.fleet]

    solver = factory.get_vrp_solver()
    result = solver.solve(depot, stops, vehicles, speed_kmph=body.road_speed_kmph)

    plan = repo.create_vrp_plan(db, {
        "tenant_id": tenant_id, "depot_node_id": body.depot_node_id,
        "window_start": body.window_start, "window_end": body.window_end,
        "fleet": [v.model_dump() for v in body.fleet],
        "solver_used": result.solver, "status": "PLANNED", "created_by": user_id,
    })
    for i, rt in enumerate(result.routes):
        repo.add_trip(db, {
            "vrp_plan_id": plan.vrp_plan_id, "tenant_id": tenant_id,
            "vehicle_ref": rt.vehicle_ref, "driver_ref": rt.driver_ref, "sequence": i,
            "stops": rt.stops, "total_distance_km": rt.total_distance_km,
            "total_time_hours": rt.total_time_hours, "status": "PLANNED",
        }, commit=False)
    db.commit()
    db.refresh(plan)
    return plan, repo.trips_for_plan(db, plan.vrp_plan_id), result.unassigned


def update_trip_status(db: Session, trip_id: UUID, new_status: str, tenant_id: UUID):
    trip = repo.get_trip(db, trip_id)
    if not trip or trip.tenant_id != tenant_id:
        raise HTTPException(status_code=404, detail="Trip not found")
    allowed = {"DISPATCHED", "ACCEPTED", "REJECTED"}
    if new_status not in allowed:
        raise HTTPException(status_code=400, detail=f"status must be one of {sorted(allowed)}")
    trip.status = new_status
    if new_status == "ACCEPTED":
        trip.accepted_at = _now()
    repo.save(db, trip)
    return trip


# ============ E10-S3 : guarded re-routing ============
def _current_path_from_plan(db: Session, plan) -> tuple[RoutePath, str, str]:
    """Reconstruct the plan's current route (chosen option, else the balanced option)."""
    options = repo.options_for_plan(db, plan.plan_id)
    if not options:
        raise HTTPException(status_code=409, detail="Plan has no options to reroute from.")
    chosen = next((o for o in options if o.option_id == plan.chosen_option_id), None)
    chosen = chosen or next((o for o in options if o.option_type == "BALANCED"), options[0])
    legs = [NetworkLeg(leg_id=l["leg_id"], from_node=l["from_node"], to_node=l["to_node"], mode=l["mode"],
                       cost=float(l["cost"]), transit_hours=float(l["transit_hours"]),
                       reliability=float(l["reliability"])) for l in chosen.legs]
    path = RoutePath(legs=legs, total_cost=float(chosen.total_cost),
                     total_transit_hours=float(chosen.total_transit_hours),
                     reliability_score=float(chosen.reliability_score))
    return path, str(plan.origin_node_id), str(plan.dest_node_id)


def propose_reroute(db: Session, body: RerouteRequest, tenant_id: UUID):
    plan = repo.get_plan(db, body.routing_plan_id)
    if not plan or plan.tenant_id != tenant_id:
        raise HTTPException(status_code=404, detail="Routing plan not found")

    current, origin, dest = _current_path_from_plan(db, plan)
    rows = repo.visible_legs(db, tenant_id, plan.allowed_modes)
    network = _rows_to_network(rows, plan.cargo_units)

    disruption = body.disruption.model_dump()
    result = reroute_engine.build_proposal(network, origin, dest, current, disruption)

    proposed_json = None
    if result.proposed is not None:
        proposed_json = {
            "legs": _path_legs_json(result.proposed),
            "total_cost": round(result.proposed.total_cost, 2),
            "total_transit_hours": round(result.proposed.total_transit_hours, 2),
            "reliability_score": round(result.proposed.reliability_score, 5),
        }

    return repo.create_proposal(db, {
        "tenant_id": tenant_id, "routing_plan_id": plan.plan_id, "shipment_id": plan.shipment_id,
        "disruption_type": body.disruption.type.upper(), "disruption_detail": disruption.get("detail"),
        "what_changed": result.what_changed, "proposed_option": proposed_json,
        "delta_cost": result.delta_cost, "delta_transit_hours": result.delta_transit_hours,
        "risk_note": result.risk_note, "policy_source": result.policy_source,
        "out_of_distribution": result.out_of_distribution, "status": "PENDING",
    })


def decide_reroute(db: Session, proposal_id: UUID, body: RerouteDecision, tenant_id: UUID, user_id: UUID):
    proposal = repo.get_proposal(db, proposal_id)
    if not proposal or proposal.tenant_id != tenant_id:
        raise HTTPException(status_code=404, detail="Proposal not found")
    if proposal.status != "PENDING":
        raise HTTPException(status_code=409, detail=f"Proposal already {proposal.status}")

    proposal.decided_by = user_id
    proposal.decided_at = _now()
    if body.approve:
        if not proposal.proposed_option:
            raise HTTPException(status_code=409, detail="No alternative route to approve.")
        proposal.status = "APPROVED"
        # Human-approved: record the alternative as the plan's chosen route (no auto-execution).
        plan = repo.get_plan(db, proposal.routing_plan_id)
        opt = repo.add_option(db, {
            "plan_id": plan.plan_id, "tenant_id": tenant_id, "option_type": "REROUTE",
            "total_cost": proposal.proposed_option["total_cost"], "cost_currency": "INR",
            "total_transit_hours": proposal.proposed_option["total_transit_hours"],
            "reliability_score": proposal.proposed_option["reliability_score"],
            "legs": proposal.proposed_option["legs"],
            "basis": {"source": "reroute", "proposal_id": str(proposal.proposal_id)},
            "assumptions": {"human_approved": True, "disruption_type": proposal.disruption_type},
        })
        plan.chosen_option_id = opt.option_id
        plan.chosen_reason = f"Reroute approved after {proposal.disruption_type} disruption."
        plan.status = "CHOSEN"
        repo.save(db, plan)
    else:
        proposal.status = "REJECTED"
        proposal.rejection_reason = body.rejection_reason  # feedback for a future policy
    repo.save(db, proposal)
    return proposal


# ============ E10-S4 : slot booking ============
def create_slot(db: Session, body: SlotInventoryCreate, tenant_id: UUID):
    _require_node(db, body.facility_node_id)
    if body.slot_end <= body.slot_start:
        raise HTTPException(status_code=400, detail="slot_end must be after slot_start")
    if body.capacity < 1:
        raise HTTPException(status_code=400, detail="capacity must be >= 1")
    return repo.create_slot(db, {
        "tenant_id": tenant_id, "facility_node_id": body.facility_node_id,
        "slot_start": body.slot_start, "slot_end": body.slot_end,
        "capacity": body.capacity, "is_integrated": body.is_integrated,
    })


def book_slot(db: Session, body: SlotBookingCreate, tenant_id: UUID, user_id: UUID):
    _require_node(db, body.facility_node_id)
    if body.requested_end <= body.requested_start:
        raise HTTPException(status_code=400, detail="requested_end must be after requested_start")

    slot = None
    if body.slot_id:
        slot = repo.get_slot(db, body.slot_id)
        if not slot or slot.tenant_id != tenant_id:
            raise HTTPException(status_code=404, detail="Slot not found")
        if slot.booked_count >= slot.capacity:
            raise HTTPException(status_code=409, detail="Slot is at capacity")
    else:
        slot = repo.find_fitting_slot(db, body.facility_node_id, body.requested_start, body.requested_end)

    if slot is not None and slot.is_integrated:
        slot.booked_count = (slot.booked_count or 0) + 1
        repo.save(db, slot)
        status_val = "BOOKED"
    else:
        # Facility does not integrate (or no matching slot): hold the intended slot,
        # adherence tracked manually.
        status_val = "HELD"

    return repo.create_booking(db, {
        "tenant_id": tenant_id, "slot_id": slot.slot_id if (slot and status_val == "BOOKED") else None,
        "facility_node_id": body.facility_node_id, "trip_id": body.trip_id,
        "requested_start": body.requested_start, "requested_end": body.requested_end,
        "status": status_val, "created_by": user_id,
    })


def reschedule_booking(db: Session, booking_id: UUID, body: SlotReschedule, tenant_id: UUID):
    booking = repo.get_booking(db, booking_id)
    if not booking or booking.tenant_id != tenant_id:
        raise HTTPException(status_code=404, detail="Booking not found")
    if body.requested_end <= body.requested_start:
        raise HTTPException(status_code=400, detail="requested_end must be after requested_start")
    booking.requested_start = body.requested_start
    booking.requested_end = body.requested_end
    booking.status = "RESCHEDULED"
    repo.save(db, booking)
    return booking  # notification to driver/facility is emitted by the caller layer


def record_adherence(db: Session, booking_id: UUID, body: SlotAdherenceUpdate, tenant_id: UUID):
    booking = repo.get_booking(db, booking_id)
    if not booking or booking.tenant_id != tenant_id:
        raise HTTPException(status_code=404, detail="Booking not found")
    allowed = {"ON_TIME", "LATE", "MISSED"}
    if body.adherence not in allowed:
        raise HTTPException(status_code=400, detail=f"adherence must be one of {sorted(allowed)}")
    booking.adherence = body.adherence
    if body.queue_time_minutes is not None:
        booking.queue_time_minutes = body.queue_time_minutes
    if booking.status not in ("CANCELLED", "NO_SHOW"):
        booking.status = "COMPLETED"
    repo.save(db, booking)
    return booking


def facility_queue_stats(db: Session, facility_node_id: UUID, tenant_id: UUID) -> dict:
    _require_node(db, facility_node_id)
    bookings = repo.bookings_for_facility(db, facility_node_id)
    bookings = [b for b in bookings if b.tenant_id == tenant_id]
    queue_times = [float(b.queue_time_minutes) for b in bookings if b.queue_time_minutes is not None]
    adherence_counts: dict[str, int] = {}
    for b in bookings:
        if b.adherence:
            adherence_counts[b.adherence] = adherence_counts.get(b.adherence, 0) + 1
    return {
        "facility_node_id": str(facility_node_id),
        "total_bookings": len(bookings),
        "avg_queue_time_minutes": round(sum(queue_times) / len(queue_times), 2) if queue_times else None,
        "max_queue_time_minutes": max(queue_times) if queue_times else None,
        "adherence_counts": adherence_counts,
        "measured_samples": len(queue_times),
    }
