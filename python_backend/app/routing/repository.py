from uuid import UUID
from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.models.transport_leg import TransportNetworkLeg
from app.models.routing_plan import RoutingPlan
from app.models.route_option import RouteOption
from app.models.vrp_plan import VrpPlan
from app.models.vrp_trip import VrpTrip
from app.models.reroute_proposal import RerouteProposal
from app.models.slot_inventory import SlotInventory
from app.models.slot_booking import SlotBooking
from app.models.node_master import NodeMaster
from app.models.shipment import Shipment


# --- nodes / shipments -------------------------------------------------------
def get_node(db: Session, node_id: UUID) -> NodeMaster | None:
    return db.query(NodeMaster).filter(NodeMaster.node_id == node_id).first()


def get_shipment(db: Session, shipment_id: UUID) -> Shipment | None:
    return db.query(Shipment).filter(Shipment.id == shipment_id).first()


# --- transport legs (network model) -----------------------------------------
def create_leg(db: Session, data: dict) -> TransportNetworkLeg:
    obj = TransportNetworkLeg(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def visible_legs(db: Session, tenant_id: UUID, allowed_modes: list[str] | None = None) -> list[TransportNetworkLeg]:
    """Active legs the tenant may route over: its own plus global (tenant_id NULL)."""
    q = db.query(TransportNetworkLeg).filter(
        TransportNetworkLeg.status == "ACTIVE",
        or_(TransportNetworkLeg.tenant_id == tenant_id, TransportNetworkLeg.tenant_id.is_(None)),
    )
    if allowed_modes:
        q = q.filter(TransportNetworkLeg.mode.in_([m.upper() for m in allowed_modes]))
    return q.all()


# --- routing plans / options -------------------------------------------------
def create_plan(db: Session, data: dict) -> RoutingPlan:
    obj = RoutingPlan(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get_plan(db: Session, plan_id: UUID) -> RoutingPlan | None:
    return db.query(RoutingPlan).filter(RoutingPlan.plan_id == plan_id).first()


def add_option(db: Session, data: dict, commit: bool = True) -> RouteOption:
    obj = RouteOption(**data)
    db.add(obj)
    if commit:
        db.commit()
        db.refresh(obj)
    return obj


def options_for_plan(db: Session, plan_id: UUID) -> list[RouteOption]:
    return db.query(RouteOption).filter(RouteOption.plan_id == plan_id).order_by(RouteOption.option_type).all()


def get_option(db: Session, option_id: UUID) -> RouteOption | None:
    return db.query(RouteOption).filter(RouteOption.option_id == option_id).first()


# --- VRP ---------------------------------------------------------------------
def create_vrp_plan(db: Session, data: dict) -> VrpPlan:
    obj = VrpPlan(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get_vrp_plan(db: Session, vrp_plan_id: UUID) -> VrpPlan | None:
    return db.query(VrpPlan).filter(VrpPlan.vrp_plan_id == vrp_plan_id).first()


def add_trip(db: Session, data: dict, commit: bool = True) -> VrpTrip:
    obj = VrpTrip(**data)
    db.add(obj)
    if commit:
        db.commit()
        db.refresh(obj)
    return obj


def trips_for_plan(db: Session, vrp_plan_id: UUID) -> list[VrpTrip]:
    return db.query(VrpTrip).filter(VrpTrip.vrp_plan_id == vrp_plan_id).order_by(VrpTrip.sequence).all()


def get_trip(db: Session, trip_id: UUID) -> VrpTrip | None:
    return db.query(VrpTrip).filter(VrpTrip.trip_id == trip_id).first()


# --- reroute proposals -------------------------------------------------------
def create_proposal(db: Session, data: dict) -> RerouteProposal:
    obj = RerouteProposal(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get_proposal(db: Session, proposal_id: UUID) -> RerouteProposal | None:
    return db.query(RerouteProposal).filter(RerouteProposal.proposal_id == proposal_id).first()


def proposals_for_plan(db: Session, plan_id: UUID) -> list[RerouteProposal]:
    return (db.query(RerouteProposal)
            .filter(RerouteProposal.routing_plan_id == plan_id)
            .order_by(RerouteProposal.created_at.desc()).all())


# --- slots -------------------------------------------------------------------
def create_slot(db: Session, data: dict) -> SlotInventory:
    obj = SlotInventory(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get_slot(db: Session, slot_id: UUID) -> SlotInventory | None:
    return db.query(SlotInventory).filter(SlotInventory.slot_id == slot_id).first()


def find_fitting_slot(db: Session, facility_node_id: UUID, start, end) -> SlotInventory | None:
    """Earliest integrated slot at the facility covering [start,end] with spare capacity."""
    return (db.query(SlotInventory)
            .filter(SlotInventory.facility_node_id == facility_node_id,
                    SlotInventory.is_integrated.is_(True),
                    SlotInventory.slot_start <= start,
                    SlotInventory.slot_end >= end,
                    SlotInventory.booked_count < SlotInventory.capacity)
            .order_by(SlotInventory.slot_start).first())


def create_booking(db: Session, data: dict) -> SlotBooking:
    obj = SlotBooking(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get_booking(db: Session, booking_id: UUID) -> SlotBooking | None:
    return db.query(SlotBooking).filter(SlotBooking.booking_id == booking_id).first()


def bookings_for_facility(db: Session, facility_node_id: UUID) -> list[SlotBooking]:
    return (db.query(SlotBooking)
            .filter(SlotBooking.facility_node_id == facility_node_id)
            .order_by(SlotBooking.requested_start).all())


def save(db: Session, obj) -> None:
    db.commit()
    db.refresh(obj)
