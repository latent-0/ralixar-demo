import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Numeric
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base

class DeclarationItem(Base):
    """
    Line items within a Bill of Entry or Shipping Bill.
    """
    __tablename__ = "declaration_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    declaration_id = Column(UUID(as_uuid=True), ForeignKey("declarations.id", ondelete="CASCADE"), nullable=False, index=True)
    
    sequence_number = Column(Integer, nullable=False)
    item_master_id = Column(UUID(as_uuid=True), ForeignKey("item_master.item_id", ondelete="SET NULL"), nullable=True)
    
    hs_code = Column(String(20), nullable=False)
    description = Column(String(500), nullable=False)
    
    quantity = Column(Numeric(15, 4), nullable=False)
    uqc = Column(String(10), nullable=False) # Unit Quantity Code
    
    unit_price = Column(Numeric(15, 4), nullable=True)
    assessable_value = Column(Numeric(15, 4), nullable=False)
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
