import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.base import Base

class TradeDocumentMaster(Base):
    __tablename__ = "trade_document_master"

    document_type_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_code = Column(String(50), unique=True, nullable=False, index=True)
    document_name = Column(String(255), nullable=False)
    document_category = Column(String(100))
    country_id = Column(UUID(as_uuid=True), ForeignKey("country_master.country_id", ondelete="SET NULL"), nullable=True)
    version = Column(String(20))
    status = Column(String(50), nullable=False, default="ACTIVE")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    country = relationship("CountryMaster")