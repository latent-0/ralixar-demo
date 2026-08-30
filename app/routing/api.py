from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.concurrency import run_in_threadpool
from loguru import logger
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, get_current_user
from app.models.user import User
from app.auth.schemas import StandardResponse
from app.events.producer import usage_producer
from app.events.schemas import UsageEvent

from app.routing import service
from app.routing.schemas import (
    TransportLegCreate, TransportLegResponse,
    RoutingPlanCreate, RoutingPlanResponse, RouteOptionResponse, ChooseRouteRequest,
    VrpPlanCreate, VrpPlanResponse, VrpTripResponse, TripStatusUpdate,
    RerouteRequest, RerouteProposalResponse, RerouteDecision,
    SlotInventoryCreate, SlotInventoryResponse, SlotBookingCreate, SlotBookingResponse,
    SlotReschedule, SlotAdherenceUpdate,
)

router = APIRouter()


async def _meter(tenant_id: UUID, meter_name: str, correlation_id: str) -> None:
    try:
        await usage_producer.emit_usage_event(UsageEvent(
            tenant_id=tenant_id, meter_name=meter_name, quantity=1.0,
            idempotency_key=f"{meter_name}:{correlation_id}", correlation_id=correlation_id,
        ))
    except Exception as e:
        logger.warning(f"Failed to emit usage event {meter_name}: {e}")


# ============ E10-S1 : intermodal routing ============
@router.post("/legs", response_model=StandardResponse, status_code=201)
def create_leg(body: TransportLegCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.create_leg(db, body, current_user.tenant_id)
    return StandardResponse(success=True, message="Transport leg created", data=TransportLegResponse.model_validate(obj).model_dump())


@router.post("/optimise", response_model=StandardResponse, status_code=201)
async def optimise_route(body: RoutingPlanCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    plan, options = await run_in_threadpool(service.optimise_route, db, body, current_user.tenant_id, current_user.user_id)
    await _meter(current_user.tenant_id, "ROUTE_OPTIMISATION_RUN", str(plan.plan_id))
    payload = RoutingPlanResponse.model_validate(plan)
    payload.options = [RouteOptionResponse.model_validate(o) for o in options]
    return StandardResponse(success=True, message=f"{len(options)} route option(s) computed", data=payload.model_dump())


@router.get("/plans/{plan_id}", response_model=StandardResponse)
def get_plan(plan_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    from app.routing import repository as repo
    plan = repo.get_plan(db, plan_id)
    if not plan or plan.tenant_id != current_user.tenant_id:
        return StandardResponse(success=False, message="Routing plan not found", data=None)
    payload = RoutingPlanResponse.model_validate(plan)
    payload.options = [RouteOptionResponse.model_validate(o) for o in repo.options_for_plan(db, plan_id)]
    return StandardResponse(success=True, message="Routing plan fetched", data=payload.model_dump())


@router.post("/plans/{plan_id}/choose", response_model=StandardResponse)
def choose_route(plan_id: UUID, body: ChooseRouteRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    plan = service.choose_route(db, plan_id, body, current_user.tenant_id)
    return StandardResponse(success=True, message="Route chosen", data=RoutingPlanResponse.model_validate(plan).model_dump())


# ============ E10-S2 : drayage VRP ============
@router.post("/vrp/plan", response_model=StandardResponse, status_code=201)
async def plan_vrp(body: VrpPlanCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    plan, trips, unassigned = await run_in_threadpool(service.plan_vrp, db, body, current_user.tenant_id, current_user.user_id)
    await _meter(current_user.tenant_id, "VRP_PLAN_RUN", str(plan.vrp_plan_id))
    payload = VrpPlanResponse.model_validate(plan)
    payload.trips = [VrpTripResponse.model_validate(t) for t in trips]
    payload.unassigned = unassigned
    return StandardResponse(success=True, message=f"{len(trips)} trip(s) planned ({plan.solver_used})", data=payload.model_dump())


@router.get("/vrp/plans/{vrp_plan_id}", response_model=StandardResponse)
def get_vrp_plan(vrp_plan_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    from app.routing import repository as repo
    plan = repo.get_vrp_plan(db, vrp_plan_id)
    if not plan or plan.tenant_id != current_user.tenant_id:
        return StandardResponse(success=False, message="VRP plan not found", data=None)
    payload = VrpPlanResponse.model_validate(plan)
    payload.trips = [VrpTripResponse.model_validate(t) for t in repo.trips_for_plan(db, vrp_plan_id)]
    return StandardResponse(success=True, message="VRP plan fetched", data=payload.model_dump())


@router.post("/vrp/trips/{trip_id}/status", response_model=StandardResponse)
def update_trip(trip_id: UUID, body: TripStatusUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    trip = service.update_trip_status(db, trip_id, body.status, current_user.tenant_id)
    return StandardResponse(success=True, message=f"Trip {body.status.lower()}", data=VrpTripResponse.model_validate(trip).model_dump())


# ============ E10-S3 : guarded re-routing ============
@router.post("/reroute/propose", response_model=StandardResponse, status_code=201)
def propose_reroute(body: RerouteRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    proposal = service.propose_reroute(db, body, current_user.tenant_id)
    return StandardResponse(success=True, message="Reroute proposal created (pending approval)",
                            data=RerouteProposalResponse.model_validate(proposal).model_dump())


@router.get("/plans/{plan_id}/reroute-proposals", response_model=StandardResponse)
def list_proposals(plan_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    from app.routing import repository as repo
    plan = repo.get_plan(db, plan_id)
    if not plan or plan.tenant_id != current_user.tenant_id:
        return StandardResponse(success=False, message="Routing plan not found", data=None)
    objs = repo.proposals_for_plan(db, plan_id)
    return StandardResponse(success=True, message="Proposals fetched",
                            data=[RerouteProposalResponse.model_validate(o).model_dump() for o in objs])


@router.post("/reroute/{proposal_id}/decide", response_model=StandardResponse)
def decide_reroute(proposal_id: UUID, body: RerouteDecision, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    proposal = service.decide_reroute(db, proposal_id, body, current_user.tenant_id, current_user.user_id)
    return StandardResponse(success=True, message=f"Proposal {proposal.status.lower()}",
                            data=RerouteProposalResponse.model_validate(proposal).model_dump())


# ============ E10-S4 : slot booking ============
@router.post("/slots", response_model=StandardResponse, status_code=201)
def create_slot(body: SlotInventoryCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.create_slot(db, body, current_user.tenant_id)
    return StandardResponse(success=True, message="Slot inventory created", data=SlotInventoryResponse.model_validate(obj).model_dump())


@router.post("/slots/book", response_model=StandardResponse, status_code=201)
def book_slot(body: SlotBookingCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.book_slot(db, body, current_user.tenant_id, current_user.user_id)
    return StandardResponse(success=True, message=f"Slot {obj.status.lower()}", data=SlotBookingResponse.model_validate(obj).model_dump())


@router.post("/bookings/{booking_id}/reschedule", response_model=StandardResponse)
def reschedule(booking_id: UUID, body: SlotReschedule, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.reschedule_booking(db, booking_id, body, current_user.tenant_id)
    return StandardResponse(success=True, message="Booking rescheduled", data=SlotBookingResponse.model_validate(obj).model_dump())


@router.post("/bookings/{booking_id}/adherence", response_model=StandardResponse)
def record_adherence(booking_id: UUID, body: SlotAdherenceUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.record_adherence(db, booking_id, body, current_user.tenant_id)
    return StandardResponse(success=True, message="Adherence recorded", data=SlotBookingResponse.model_validate(obj).model_dump())


@router.get("/facilities/{facility_node_id}/queue-stats", response_model=StandardResponse)
def queue_stats(facility_node_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    stats = service.facility_queue_stats(db, facility_node_id, current_user.tenant_id)
    return StandardResponse(success=True, message="Queue stats computed", data=stats)
