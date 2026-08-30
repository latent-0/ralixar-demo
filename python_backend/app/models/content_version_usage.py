import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base


class ContentVersionUsage(Base):
    """Polymorphic usage log - future duty lines / classification decisions record which version they used."""
    __tablename__ = "content_version_usage"

    usage_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content_version_id = Column(UUID(as_uuid=True), ForeignKey("content_version.content_version_id", ondelete="RESTRICT"), nullable=False, index=True)
    consumer_type = Column(String(50), nullable=False, index=True)
    consumer_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    used_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
