import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Numeric, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.db.base import Base


class RouteOption(Base):
    """
    E10-S1 / R-1001 - one distinct recommended route for a plan.

    The optimiser returns a small set (cheapest / fastest / most reliable /
    balanced) rather than a single answer. Each option carries its cost, time and
    reliability basis and the assumptions used, so the recommendation comes with
    receipts.
    """

    __tablename__ = "route_options"

    option_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plan_id = Column(UUID(as_uuid=True), ForeignKey("routing_plans.plan_id", ondelete="CASCADE"), nullable=False, index=True)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)

    option_type = Column(String(20), nullable=False)    # CHEAPEST, FASTEST, RELIABLE, BALANCED
    total_cost = Column(Numeric(14, 2), nullable=False)
    cost_currency = Column(String(3), nullable=False, default="INR")
    total_transit_hours = Column(Numeric(10, 2), nullable=False)
    reliability_score = Column(Numeric(6, 5), nullable=False)   # product of leg reliabilities, 0..1

    legs = Column(JSONB, nullable=False)                # ordered legs with per-leg cost/time/mode
    basis = Column(JSONB)                               # how cost/time/reliability were derived
    assumptions = Column(JSONB)                         # solver, currency, capacity filter, etc.

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
