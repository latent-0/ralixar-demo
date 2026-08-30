import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Boolean, func
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base


class SlotInventory(Base):
    """
    E10-S4 / R-1004 - a bookable gate/appointment slot at a facility.

    Capacity per slot window at a CFS/ICD/plant. ``is_integrated`` marks facilities
    whose systems the platform can book against directly; where false, the platform
    still holds the intended slot and tracks adherence manually.
    """

    __tablename__ = "slot_inventories"

    slot_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)
    facility_node_id = Column(UUID(as_uuid=True), ForeignKey("node_master.node_id", ondelete="CASCADE"), nullable=False, index=True)

    slot_start = Column(DateTime(timezone=True), nullable=False)
    slot_end = Column(DateTime(timezone=True), nullable=False)
    capacity = Column(Integer, nullable=False)
    booked_count = Column(Integer, nullable=False, default=0)
    is_integrated = Column(Boolean, nullable=False, default=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
