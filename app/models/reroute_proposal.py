import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Numeric, Boolean, Text, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.db.base import Base


class RerouteProposal(Base):
    """
    E10-S3 / R-1003 - a guarded dynamic re-routing recommendation.

    A disruption (congestion, closure, strike, weather) triggers a re-plan PROPOSAL
    that states what changed, what it costs, what it saves and what it risks. Human
    approval is mandatory by architectural decision - there is no autonomous
    execution path, so a proposal only ever moves PENDING -> APPROVED / REJECTED via
    a person. Rejections keep their reason (feedback for a future policy). The
    shipped path is deterministic rule-based; a learned RL policy is a guarded,
    distribution-checked option recorded in ``policy_source``.
    """

    __tablename__ = "reroute_proposals"

    proposal_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)
    routing_plan_id = Column(UUID(as_uuid=True), ForeignKey("routing_plans.plan_id", ondelete="CASCADE"), nullable=False, index=True)
    shipment_id = Column(UUID(as_uuid=True), ForeignKey("shipments.id", ondelete="SET NULL"), nullable=True)

    disruption_type = Column(String(30), nullable=False)   # CONGESTION, CLOSURE, STRIKE, WEATHER, OTHER
    disruption_detail = Column(JSONB)
    what_changed = Column(Text)
    proposed_option = Column(JSONB)                     # the alternative route (legs + totals)
    delta_cost = Column(Numeric(14, 2))                 # proposed - current (negative = saves)
    delta_transit_hours = Column(Numeric(10, 2))
    risk_note = Column(Text)

    policy_source = Column(String(20), nullable=False, default="RULE_BASED")  # RULE_BASED, RL_POLICY
    out_of_distribution = Column(Boolean, nullable=False, default=False)

    status = Column(String(20), nullable=False, default="PENDING")   # PENDING, APPROVED, REJECTED
    decided_by = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    decided_at = Column(DateTime(timezone=True))
    rejection_reason = Column(Text)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
