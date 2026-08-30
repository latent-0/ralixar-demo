import uuid
from sqlalchemy import Column, String, Date, DateTime, ForeignKey, Numeric, func
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base


class ExchangeRate(Base):
    """
    Dual-rate store via rate_type (CBIC vs RBI) - never interchangeable;
    every resolving query MUST filter rate_type. Immutable/supersede
    pattern. A missing rate is a hard 404, never a market fallback.
    """
    __tablename__ = "exchange_rate"

    rate_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rate_type = Column(String(10), nullable=False, index=True)
    currency_code = Column(String(3), nullable=False, index=True)
    exchange_rate = Column(Numeric(14, 4), nullable=False)
    effective_from = Column(Date, nullable=False)
    effective_to = Column(Date, nullable=True)
    notification_reference = Column(String(255))
    notification_date = Column(Date)
    status = Column(String(20), nullable=False, default="ACTIVE")
    published_by = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    published_at = Column(DateTime(timezone=True), nullable=True)
    source_reference = Column(String(100))
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
