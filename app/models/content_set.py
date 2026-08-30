import uuid
from sqlalchemy import Column, String, Date, DateTime, Integer, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.base import Base


class ContentSet(Base):
    __tablename__ = "content_set"
    __table_args__ = (UniqueConstraint("content_set_code", name="uq_content_set_code"),)

    content_set_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content_set_code = Column(String(50), nullable=False, index=True)
    content_set_name = Column(String(255), nullable=False)
    description = Column(Text)

    ownership_type = Column(String(20), nullable=False)
    licensor_name = Column(String(255))
    licence_reference = Column(String(100))
    licence_expiry_date = Column(Date)
    fallback_plan = Column(Text)
    refresh_sla_hours = Column(Integer)
    source_authority = Column(String(100))

    status = Column(String(20), nullable=False, default="ACTIVE")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    versions = relationship("ContentVersion", back_populates="content_set", cascade="all, delete-orphan")
