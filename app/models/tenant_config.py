import uuid
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, func, Boolean
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.db.base import Base

class TenantConfiguration(Base):
    __tablename__ = "tenant_configurations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    
    # Stores the actual configuration elements: branding, thresholds, decision tables, etc.
    config_data = Column(JSONB, nullable=False, server_default='{}')
    
    changed_by = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=True) # Could be null if system generated
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
