import uuid
from sqlalchemy import Column, String, DateTime, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.db.base import Base


class WorkingCalendarMaster(Base):
    """
    Consolidated: holidays live in holidays (JSONB list of
    {"holiday_date": "YYYY-MM-DD", "holiday_name": "..."}) instead of a
    working_calendar_holiday table. NOTE: is-working-day weekend logic is
    hardcoded Sat/Sun in the service - known limitation for non-IN packs.
    """
    __tablename__ = "working_calendar_master"
    __table_args__ = (UniqueConstraint("calendar_code", name="uq_working_calendar_code"),)

    calendar_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    calendar_code = Column(String(50), nullable=False, index=True)
    calendar_name = Column(String(255), nullable=False)
    country_pack_code = Column(String(20), nullable=False, index=True)
    timezone = Column(String(50))

    holidays = Column(JSONB, nullable=False, default=list)

    status = Column(String(20), nullable=False, default="ACTIVE")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
