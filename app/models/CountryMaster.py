import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.base import Base


class CountryMaster(Base):
    __tablename__ = "country_master"

    country_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    iso_code = Column(String(10), unique=True, nullable=False, index=True)
    country_name = Column(String(255), nullable=False)
    currency = Column(String(10))
    timezone = Column(String(50))
    trade_region = Column(String(100))
    status = Column(String(50), nullable=False, default="ACTIVE")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    customers = relationship("CustomerMaster", back_populates="country")