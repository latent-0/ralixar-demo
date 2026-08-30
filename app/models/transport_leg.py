import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Numeric, Integer, Date, func
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base


class TransportNetworkLeg(Base):
    """
    E10-S1 / R-1001 - one edge of the intermodal network (Module M10).

    A directed leg between two nodes for a given mode, carrying the cost, transit,
    reliability and capacity the route optimiser reasons over. Global legs (shared
    schedules/lanes) have tenant_id NULL; a tenant may add private legs.
    """

    __tablename__ = "transport_legs"

    leg_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=True, index=True)

    from_node_id = Column(UUID(as_uuid=True), ForeignKey("node_master.node_id", ondelete="CASCADE"), nullable=False, index=True)
    to_node_id = Column(UUID(as_uuid=True), ForeignKey("node_master.node_id", ondelete="CASCADE"), nullable=False, index=True)

    mode = Column(String(10), nullable=False)          # OCEAN, AIR, RAIL, ROAD
    carrier = Column(String(100))
    service_name = Column(String(100))

    cost_amount = Column(Numeric(14, 2), nullable=False)
    cost_currency = Column(String(3), nullable=False, default="INR")
    transit_hours = Column(Numeric(10, 2), nullable=False)
    reliability = Column(Numeric(5, 4), nullable=False, default=0.9)   # 0..1 on-time probability
    capacity_units = Column(Integer)                    # NULL = effectively unconstrained

    valid_from = Column(Date)
    valid_to = Column(Date)
    status = Column(String(20), nullable=False, default="ACTIVE")

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
