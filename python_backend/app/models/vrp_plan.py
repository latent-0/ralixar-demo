import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.db.base import Base


class VrpPlan(Base):
    """
    E10-S2 / R-1002 - a drayage / first-last-mile vehicle-routing run.

    Captures the depot, the planning window and the fleet, and records which solver
    produced the plan (OR-Tools primary, deterministic heuristic fallback). The
    resulting trips live in vrp_trips.
    """

    __tablename__ = "vrp_plans"

    vrp_plan_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)

    depot_node_id = Column(UUID(as_uuid=True), ForeignKey("node_master.node_id", ondelete="CASCADE"), nullable=False)
    window_start = Column(DateTime(timezone=True), nullable=False)
    window_end = Column(DateTime(timezone=True), nullable=False)
    fleet = Column(JSONB, nullable=False)               # [{vehicle_ref, capacity, max_hours, driver_ref}]

    solver_used = Column(String(30), nullable=False, default="unknown")
    status = Column(String(20), nullable=False, default="PLANNED")

    created_by = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
