import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Boolean, Text, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.db.base import Base


class RoutingPlan(Base):
    """
    E10-S1 / R-1001 - a route optimisation request and its chosen outcome.

    Holds the origin/destination, cargo and constraints, and (once the user decides)
    the chosen option with the reason - including when the user overrides the
    recommendation, so the choice is on the record either way.
    """

    __tablename__ = "routing_plans"

    plan_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)
    shipment_id = Column(UUID(as_uuid=True), ForeignKey("shipments.id", ondelete="SET NULL"), nullable=True, index=True)

    origin_node_id = Column(UUID(as_uuid=True), ForeignKey("node_master.node_id", ondelete="CASCADE"), nullable=False)
    dest_node_id = Column(UUID(as_uuid=True), ForeignKey("node_master.node_id", ondelete="CASCADE"), nullable=False)

    allowed_modes = Column(JSONB)                       # e.g. ["OCEAN","ROAD"]; NULL = any
    cargo_units = Column(Integer, nullable=False, default=1)
    objective_requested = Column(String(20), nullable=False, default="ALL")

    status = Column(String(20), nullable=False, default="PLANNED")   # PLANNED, CHOSEN
    chosen_option_id = Column(UUID(as_uuid=True))       # RouteOption.option_id (no FK: set after options exist)
    chosen_reason = Column(Text)
    is_override = Column(Boolean, nullable=False, default=False)

    created_by = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
