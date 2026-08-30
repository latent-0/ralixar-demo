from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime, date
from decimal import Decimal
from uuid import UUID


# ============ E10-S1 : intermodal routing ============
class TransportLegCreate(BaseModel):
    from_node_id: UUID
    to_node_id: UUID
    mode: str = Field(..., description="OCEAN | AIR | RAIL | ROAD")
    cost_amount: Decimal
    cost_currency: str = "INR"
    transit_hours: Decimal
    reliability: Decimal = Field(default=Decimal("0.9"), ge=0, le=1)
    capacity_units: Optional[int] = None
    carrier: Optional[str] = None
    service_name: Optional[str] = None
    valid_from: Optional[date] = None
    valid_to: Optional[date] = None
    is_global: bool = False


class TransportLegResponse(BaseModel):
    leg_id: UUID
    from_node_id: UUID
    to_node_id: UUID
    mode: str
    carrier: Optional[str] = None
    service_name: Optional[str] = None
    cost_amount: Decimal
    cost_currency: str
    transit_hours: Decimal
    reliability: Decimal
    capacity_units: Optional[int] = None
    status: str

    class Config:
        from_attributes = True


class RoutingPlanCreate(BaseModel):
    origin_node_id: UUID
    dest_node_id: UUID
    allowed_modes: Optional[list[str]] = None
    cargo_units: int = 1
    shipment_id: Optional[UUID] = None


class RouteOptionResponse(BaseModel):
    option_id: UUID
    option_type: str
    total_cost: Decimal
    cost_currency: str
    total_transit_hours: Decimal
    reliability_score: Decimal
    legs: list[dict[str, Any]]
    basis: Optional[dict[str, Any]] = None
    assumptions: Optional[dict[str, Any]] = None

    class Config:
        from_attributes = True


class RoutingPlanResponse(BaseModel):
    plan_id: UUID
    origin_node_id: UUID
    dest_node_id: UUID
    cargo_units: int
    status: str
    chosen_option_id: Optional[UUID] = None
    chosen_reason: Optional[str] = None
    is_override: bool
    options: list[RouteOptionResponse] = []

    class Config:
        from_attributes = True


class ChooseRouteRequest(BaseModel):
    option_id: UUID
    reason: str
    is_override: bool = Field(default=False, description="True when choosing against the recommendation")


# ============ E10-S2 : drayage VRP ============
class VrpVehicleIn(BaseModel):
    vehicle_ref: str
    capacity: int
    max_hours: float = 12.0
    driver_ref: Optional[str] = None


class VrpStopIn(BaseModel):
    node_id: UUID
    lat: Optional[float] = None      # resolved from node_master when omitted
    lon: Optional[float] = None
    demand: int = 0
    tw_start_min: float = 0.0
    tw_end_min: float = 1e9
    service_min: float = 0.0
    ref: Optional[str] = None


class VrpPlanCreate(BaseModel):
    depot_node_id: UUID
    window_start: datetime
    window_end: datetime
    fleet: list[VrpVehicleIn]
    stops: list[VrpStopIn]
    road_speed_kmph: float = 40.0


class VrpTripResponse(BaseModel):
    trip_id: UUID
    vehicle_ref: Optional[str] = None
    driver_ref: Optional[str] = None
    sequence: int
    stops: list[dict[str, Any]]
    total_distance_km: Optional[Decimal] = None
    total_time_hours: Optional[Decimal] = None
    status: str

    class Config:
        from_attributes = True


class VrpPlanResponse(BaseModel):
    vrp_plan_id: UUID
    depot_node_id: UUID
    solver_used: str
    status: str
    trips: list[VrpTripResponse] = []
    unassigned: list[str] = []

    class Config:
        from_attributes = True


class TripStatusUpdate(BaseModel):
    status: str = Field(..., description="DISPATCHED | ACCEPTED | REJECTED")


# ============ E10-S3 : guarded re-routing ============
class DisruptionIn(BaseModel):
    type: str = Field(..., description="CONGESTION | CLOSURE | STRIKE | WEATHER | OTHER")
    affected_leg_ids: Optional[list[str]] = None
    affected_node_ids: Optional[list[str]] = None
    detail: Optional[dict[str, Any]] = None


class RerouteRequest(BaseModel):
    routing_plan_id: UUID
    disruption: DisruptionIn


class RerouteProposalResponse(BaseModel):
    proposal_id: UUID
    routing_plan_id: UUID
    disruption_type: str
    what_changed: Optional[str] = None
    proposed_option: Optional[dict[str, Any]] = None
    delta_cost: Optional[Decimal] = None
    delta_transit_hours: Optional[Decimal] = None
    risk_note: Optional[str] = None
    policy_source: str
    out_of_distribution: bool
    status: str
    rejection_reason: Optional[str] = None

    class Config:
        from_attributes = True


class RerouteDecision(BaseModel):
    approve: bool
    rejection_reason: Optional[str] = None


# ============ E10-S4 : slot booking ============
class SlotInventoryCreate(BaseModel):
    facility_node_id: UUID
    slot_start: datetime
    slot_end: datetime
    capacity: int
    is_integrated: bool = False


class SlotInventoryResponse(BaseModel):
    slot_id: UUID
    facility_node_id: UUID
    slot_start: datetime
    slot_end: datetime
    capacity: int
    booked_count: int
    is_integrated: bool

    class Config:
        from_attributes = True


class SlotBookingCreate(BaseModel):
    facility_node_id: UUID
    requested_start: datetime
    requested_end: datetime
    trip_id: Optional[UUID] = None
    slot_id: Optional[UUID] = Field(default=None, description="Explicit slot; else the earliest fitting slot is used")


class SlotBookingResponse(BaseModel):
    booking_id: UUID
    slot_id: Optional[UUID] = None
    facility_node_id: UUID
    trip_id: Optional[UUID] = None
    requested_start: datetime
    requested_end: datetime
    status: str
    adherence: Optional[str] = None
    queue_time_minutes: Optional[Decimal] = None

    class Config:
        from_attributes = True


class SlotReschedule(BaseModel):
    requested_start: datetime
    requested_end: datetime


class SlotAdherenceUpdate(BaseModel):
    adherence: str = Field(..., description="ON_TIME | LATE | MISSED")
    queue_time_minutes: Optional[float] = None
