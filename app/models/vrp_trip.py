import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Numeric, Integer, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.db.base import Base


class VrpTrip(Base):
    """
    E10-S2 / R-1002 - one dispatched trip produced by a VRP plan.

    A vehicle's ordered stop sequence with per-stop ETA, ready to dispatch to the
    transporter and track acceptance against. Status walks PLANNED -> DISPATCHED ->
    ACCEPTED / REJECTED.
    """

    __tablename__ = "vrp_trips"

    trip_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    vrp_plan_id = Column(UUID(as_uuid=True), ForeignKey("vrp_plans.vrp_plan_id", ondelete="CASCADE"), nullable=False, index=True)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)

    vehicle_ref = Column(String(50))
    driver_ref = Column(String(100))
    sequence = Column(Integer, nullable=False, default=0)
    stops = Column(JSONB, nullable=False)               # ordered [{node_id, lat, lon, tw_start, tw_end, eta, demand}]

    total_distance_km = Column(Numeric(10, 2))
    total_time_hours = Column(Numeric(10, 2))

    status = Column(String(20), nullable=False, default="PLANNED")  # PLANNED, DISPATCHED, ACCEPTED, REJECTED
    accepted_at = Column(DateTime(timezone=True))

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
