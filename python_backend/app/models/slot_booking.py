import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Numeric, func
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base


class SlotBooking(Base):
    """
    E10-S4 / R-1004 - a slot booking (or intended-slot hold) tied to a trip.

    Where the facility integrates, this books against a SlotInventory row (capacity
    decremented). Where it does not, the booking is HELD as an intended slot and
    adherence is tracked manually. Queue-time per booking builds the evidence base
    that makes the case to facilities that do not yet integrate.
    """

    __tablename__ = "slot_bookings"

    booking_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)

    slot_id = Column(UUID(as_uuid=True), ForeignKey("slot_inventories.slot_id", ondelete="SET NULL"), nullable=True)
    facility_node_id = Column(UUID(as_uuid=True), ForeignKey("node_master.node_id", ondelete="CASCADE"), nullable=False, index=True)
    trip_id = Column(UUID(as_uuid=True), ForeignKey("vrp_trips.trip_id", ondelete="SET NULL"), nullable=True, index=True)

    requested_start = Column(DateTime(timezone=True), nullable=False)
    requested_end = Column(DateTime(timezone=True), nullable=False)

    # HELD (intended, no integration), BOOKED, RESCHEDULED, CANCELLED, COMPLETED, NO_SHOW
    status = Column(String(20), nullable=False, default="HELD")
    adherence = Column(String(20))                      # ON_TIME, LATE, MISSED
    queue_time_minutes = Column(Numeric(8, 2))

    created_by = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
