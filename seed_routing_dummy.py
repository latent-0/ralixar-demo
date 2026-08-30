"""
Dummy-data seeder for Epic 10 (Routing & Transportation Planning / Module M10).

The rate repository (E1-S5) and schedules (E9) that feed real routing are not all
available yet, so this seeds a small intermodal network (nodes + legs), then runs a
route optimisation, a VRP plan and a slot booking end to end on dummy data - per the
team workflow (use dummy data while dependencies land). Idempotent.

Run:  python seed_routing_dummy.py
"""
from datetime import datetime, timezone, timedelta

from sqlalchemy import text
from app.db.session import SessionLocal
from app.models.tenant import Tenant
from app.models.node_master import NodeMaster
from app.routing import service
from app.routing.schemas import (
    TransportLegCreate, RoutingPlanCreate, VrpPlanCreate, VrpVehicleIn, VrpStopIn,
    SlotInventoryCreate, SlotBookingCreate,
)

DUMMY_TENANT_CODE = "ROUTE_DEMO"


def _node(db, tenant_id, code, name, ntype, lat, lon):
    n = db.query(NodeMaster).filter(NodeMaster.node_code == code, NodeMaster.tenant_id == tenant_id).first()
    if not n:
        n = NodeMaster(tenant_id=tenant_id, organization_id=None, node_type=ntype, node_code=code,
                       node_name=name, latitude=lat, longitude=lon, source="TENANT_ENTRY", status="ACTIVE")
        db.add(n); db.commit(); db.refresh(n)
    return n


def seed():
    db = SessionLocal()
    try:
        db.execute(text("SELECT set_config('app.bypass_rls', 'on', false)"))
        tenant = db.query(Tenant).filter(Tenant.tenant_code == DUMMY_TENANT_CODE).first()
        if not tenant:
            tenant = Tenant(tenant_code=DUMMY_TENANT_CODE, tenant_name="Routing Demo Tenant",
                            tenant_type="ENTERPRISE", subscription_plan="GROWTH", country_code="IN")
            db.add(tenant); db.commit(); db.refresh(tenant)
        tid = tenant.tenant_id
        db.execute(text("SELECT set_config('app.current_tenant_id', :t, false)"), {"t": str(tid)})
        print(f"Tenant {tid}")

        # Nodes: origin plant, port, ICD, destination
        plant = _node(db, tid, "DEMO_PLANT", "Pune Plant", "PLANT", 18.5204, 73.8567)
        port = _node(db, tid, "DEMO_PORT", "JNPT Nhava Sheva", "PORT", 18.9490, 72.9525)
        icd = _node(db, tid, "DEMO_ICD", "Dronagiri ICD", "ICD", 18.9200, 72.9600)
        dest = _node(db, tid, "DEMO_DEST", "Mundra Port", "PORT", 22.7397, 69.7136)

        # Network legs: plant->port (road, 2 ways), port->dest (ocean), plant->icd->dest (rail)
        legs = [
            TransportLegCreate(from_node_id=plant.node_id, to_node_id=port.node_id, mode="ROAD",
                               cost_amount=8000, transit_hours=4, reliability=0.9, capacity_units=20),
            TransportLegCreate(from_node_id=plant.node_id, to_node_id=icd.node_id, mode="RAIL",
                               cost_amount=5000, transit_hours=10, reliability=0.85, capacity_units=40),
            TransportLegCreate(from_node_id=icd.node_id, to_node_id=dest.node_id, mode="OCEAN",
                               cost_amount=30000, transit_hours=60, reliability=0.8, capacity_units=100),
            TransportLegCreate(from_node_id=port.node_id, to_node_id=dest.node_id, mode="OCEAN",
                               cost_amount=35000, transit_hours=48, reliability=0.92, capacity_units=100),
        ]
        for lg in legs:
            service.create_leg(db, lg, tid)
        print(f"Seeded {len(legs)} transport legs")

        # S1: optimise plant -> dest
        plan, options = service.optimise_route(
            db, RoutingPlanCreate(origin_node_id=plant.node_id, dest_node_id=dest.node_id, cargo_units=5), tid, None)
        print(f"Route plan {plan.plan_id}: {[o.option_type for o in options]}")

        # S2: VRP from port depot to two delivery stops
        vplan, trips, unassigned = service.plan_vrp(db, VrpPlanCreate(
            depot_node_id=port.node_id,
            window_start=datetime(2026, 9, 1, 8, tzinfo=timezone.utc),
            window_end=datetime(2026, 9, 1, 20, tzinfo=timezone.utc),
            fleet=[VrpVehicleIn(vehicle_ref="TRK1", capacity=10, max_hours=10, driver_ref="DRV1")],
            stops=[VrpStopIn(node_id=plant.node_id, demand=4, service_min=20),
                   VrpStopIn(node_id=icd.node_id, demand=3, service_min=15)],
        ), tid, None)
        print(f"VRP plan {vplan.vrp_plan_id} via {vplan.solver_used}: {len(trips)} trip(s), unassigned={unassigned}")

        # S4: a slot at the ICD and a booking
        slot = service.create_slot(db, SlotInventoryCreate(
            facility_node_id=icd.node_id,
            slot_start=datetime(2026, 9, 1, 9, tzinfo=timezone.utc),
            slot_end=datetime(2026, 9, 1, 12, tzinfo=timezone.utc),
            capacity=2, is_integrated=True), tid)
        booking = service.book_slot(db, SlotBookingCreate(
            facility_node_id=icd.node_id,
            requested_start=datetime(2026, 9, 1, 10, tzinfo=timezone.utc),
            requested_end=datetime(2026, 9, 1, 11, tzinfo=timezone.utc)), tid, None)
        print(f"Slot {slot.slot_id} booked -> {booking.status}")

        print("\nDone. Try:")
        print(f"  GET  /routing/plans/{plan.plan_id}")
        print(f"  POST /routing/reroute/propose  {{routing_plan_id, disruption}}")
        print(f"  GET  /routing/vrp/plans/{vplan.vrp_plan_id}")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
