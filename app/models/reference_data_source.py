import uuid
from sqlalchemy import Column, String, DateTime, Integer, Boolean, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.db.base import Base


class ReferenceDataSource(Base):
    """
    Consolidated: sync run history lives in sync_telemetry (JSONB list)
    and current health is denormalized onto this row (last_successful_sync_at,
    last_sync_status, is_stale, consecutive_failures) instead of separate
    reference_data_sync_run / reference_data_source_health tables.
    """
    __tablename__ = "reference_data_source"
    __table_args__ = (UniqueConstraint("source_code", name="uq_reference_data_source_code"),)

    source_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_code = Column(String(50), nullable=False, index=True)
    source_name = Column(String(255), nullable=False)
    source_category = Column(String(30), nullable=False, index=True)
    country_pack_code = Column(String(20), nullable=False, index=True)
    is_critical = Column(Boolean, nullable=False, default=False)
    sync_sla_hours = Column(Integer)
    sync_frequency = Column(String(30))
    endpoint_reference = Column(Text)

    sync_telemetry = Column(JSONB, nullable=False, default=list)
    # [{"run_id": "...", "triggered_by": "MANUAL|SCHEDULED", "triggered_by_user_id": "...",
    #   "status": "SUCCESS|FAILED", "records_processed": 1234, "started_at": "...",
    #   "completed_at": "...", "sla_deadline": "...", "alert_raised": false,
    #   "triggered_rescreening": false, "error_message": null}]

    last_successful_sync_at = Column(DateTime(timezone=True), nullable=True)
    last_sync_status = Column(String(20), nullable=True)
    is_stale = Column(Boolean, nullable=False, default=False)
    consecutive_failures = Column(Integer, nullable=False, default=0)

    status = Column(String(20), nullable=False, default="ACTIVE")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
