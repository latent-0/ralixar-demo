import uuid
from sqlalchemy import Column, String, Date, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.db.base import Base


class ContentVersion(Base):
    """
    Effective-dated, immutable once PUBLISHED. Consolidated: the version
    diff lives in diff_log (JSONB list, generated at publish) and refresh
    pipeline telemetry in refresh_telemetry (JSONB list) instead of
    content_change_log / content_refresh_run tables.
    """
    __tablename__ = "content_version"

    content_version_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content_set_id = Column(UUID(as_uuid=True), ForeignKey("content_set.content_set_id", ondelete="CASCADE"), nullable=False, index=True)

    version_label = Column(String(50), nullable=False)
    effective_from = Column(Date, nullable=False)
    effective_to = Column(Date, nullable=True)
    publication_reference = Column(String(255))
    publication_date = Column(Date)

    status = Column(String(20), nullable=False, default="DRAFT")
    published_by = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    published_at = Column(DateTime(timezone=True), nullable=True)

    diff_log = Column(JSONB, nullable=False, default=list)
    # [{"item_key": "...", "change_type": "ADDED|MODIFIED|REMOVED",
    #   "old_payload": {...}|null, "new_payload": {...}|null,
    #   "previous_version_id": "..."}]
    refresh_telemetry = Column(JSONB, nullable=False, default=list)
    # [{"run_id": "...", "triggered_by": "MANUAL|SCHEDULED", "status": "...",
    #   "started_at": "...", "completed_at": "...", "sla_deadline": "...",
    #   "alert_raised": false}]

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    content_set = relationship("ContentSet", back_populates="versions")
    items = relationship("ContentItem", back_populates="content_version", cascade="all, delete-orphan")
