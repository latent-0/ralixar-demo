import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.db.base import Base

class Declaration(Base):
    """
    Wraps the ICEGATE payload. Represents a Bill of Entry (IMPORT) or Shipping Bill (EXPORT).
    """
    __tablename__ = "declarations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)
    shipment_id = Column(UUID(as_uuid=True), ForeignKey("shipments.id", ondelete="CASCADE"), nullable=False, index=True)
    
    declaration_type = Column(String(50), nullable=False) # BOE, SB
    variant = Column(String(50), nullable=False) # NORMAL, ADVANCE, WAREHOUSE
    status = Column(String(50), default="DRAFT", nullable=False) # DRAFT, SUBMITTED, ASSESSED, OOC
    version = Column(Integer, default=1, nullable=False)
    
    # Stores dynamic payload that gets sent to ICEGATE (e.g. AD Code, GSTIN, Total Invoice Value)
    header_data = Column(JSONB, default=dict)
    
    # The E5-S1 core feature: stores exactly where every field in `header_data` came from.
    # Format: {"ad_code": {"source_type": "master", "reference_id": "...", "timestamp": "..."}}
    field_lineage = Column(JSONB, default=dict)
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
