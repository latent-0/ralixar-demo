from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime, date
from uuid import UUID


class CalendarCreate(BaseModel):
    calendar_code: str
    calendar_name: str
    country_pack_code: str = "IN"
    timezone: Optional[str] = None


class CalendarUpdate(BaseModel):
    calendar_name: Optional[str] = None
    timezone: Optional[str] = None
    status: Optional[str] = None


class HolidayCreate(BaseModel):
    holiday_date: date
    holiday_name: str


class CalendarResponse(BaseModel):
    calendar_id: UUID
    calendar_code: str
    calendar_name: str
    country_pack_code: str
    timezone: Optional[str] = None
    holidays: list[dict[str, Any]]
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
