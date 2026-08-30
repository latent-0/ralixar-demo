import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Enum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base

class Shipment(Base):
    __tablename__ = "shipments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)
    shipment_reference = Column(String(255), nullable=False)
    
    direction = Column(String(50), nullable=False) # IMPORT or EXPORT
    mode = Column(String(50), nullable=False) # OCEAN, AIR, ROAD, RAIL
    status = Column(String(50), default="CREATED", nullable=False)
    
    port_of_loading = Column(String(50), nullable=True) # UN/LOCODE e.g. SGSIN
    port_of_discharge = Column(String(50), nullable=True) # UN/LOCODE e.g. INNSA
    
    eta = Column(DateTime(timezone=True), nullable=True)
    etd = Column(DateTime(timezone=True), nullable=True)
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
