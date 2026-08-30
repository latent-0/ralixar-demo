import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.db.base import Base


class ContentItem(Base):
    __tablename__ = "content_item"
    __table_args__ = (UniqueConstraint("content_version_id", "item_key", name="uq_content_item_version_key"),)

    content_item_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content_version_id = Column(UUID(as_uuid=True), ForeignKey("content_version.content_version_id", ondelete="CASCADE"), nullable=False, index=True)
    item_key = Column(String(100), nullable=False, index=True)
    payload = Column(JSONB, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    content_version = relationship("ContentVersion", back_populates="items")
