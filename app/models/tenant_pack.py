import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Boolean, func
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base

class TenantJurisdictionPack(Base):
    __tablename__ = "tenant_jurisdiction_packs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)
    jurisdiction_code = Column(String(50), nullable=False) # e.g. "IN"
    version_pinned = Column(String(50), nullable=False) # e.g. "1.0.0"
    is_active = Column(Boolean, default=True, nullable=False)
    
    installed_by = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=True)
    installed_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
