from pydantic import BaseModel
from typing import Optional
from datetime import datetime, date
from decimal import Decimal
from uuid import UUID


class RateCreate(BaseModel):
    rate_type: str  # CBIC, RBI
    currency_code: str
    exchange_rate: Decimal
    effective_from: date
    notification_reference: Optional[str] = None
    notification_date: Optional[date] = None
    source_reference: Optional[str] = None


class RateResponse(RateCreate):
    rate_id: UUID
    effective_to: Optional[date] = None
    status: str
    published_by: Optional[UUID] = None
    published_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True
