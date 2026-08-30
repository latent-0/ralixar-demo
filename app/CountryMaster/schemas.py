from pydantic import BaseModel, constr
from typing import Optional
from datetime import datetime
from uuid import UUID


class CountryBase(BaseModel):
    iso_code: constr(min_length=2, max_length=10)  # type: ignore
    country_name: constr(min_length=1, max_length=255)  # type: ignore
    currency: Optional[str] = None
    timezone: Optional[str] = None
    trade_region: Optional[str] = None


class CountryCreate(CountryBase):
    pass


class CountryUpdate(BaseModel):
    country_name: Optional[str] = None
    currency: Optional[str] = None
    timezone: Optional[str] = None
    trade_region: Optional[str] = None
    status: Optional[str] = None


class CountryResponse(CountryBase):
    country_id: UUID
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True