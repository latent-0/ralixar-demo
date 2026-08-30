from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from datetime import date
from typing import Optional
from app.api.dependencies import get_db, get_current_user
from app.WorkingCalendar import service
from app.WorkingCalendar.schemas import CalendarCreate, CalendarUpdate, HolidayCreate, CalendarResponse
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()


@router.post("", response_model=StandardResponse)
def create_calendar(body: CalendarCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.create(db, body)
    return StandardResponse(success=True, message="Working calendar created", data=CalendarResponse.model_validate(obj).model_dump())


@router.get("", response_model=StandardResponse)
def list_calendars(country_pack_code: Optional[str] = None, skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    objs = service.list_all(db, country_pack_code, skip, limit)
    return StandardResponse(success=True, message="Calendars fetched successfully", data=[CalendarResponse.model_validate(o).model_dump() for o in objs])


@router.get("/{calendar_id}/is-working-day", response_model=StandardResponse)
def is_working_day(calendar_id: UUID, check_date: date, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = service.is_working_day(db, calendar_id, check_date)
    return StandardResponse(success=True, message="Working day check completed", data=result)


@router.get("/{calendar_id}", response_model=StandardResponse)
def get_calendar(calendar_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.get(db, calendar_id)
    return StandardResponse(success=True, message="Calendar fetched successfully", data=CalendarResponse.model_validate(obj).model_dump())


@router.put("/{calendar_id}", response_model=StandardResponse)
def update_calendar(calendar_id: UUID, body: CalendarUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.update(db, calendar_id, body)
    return StandardResponse(success=True, message="Calendar updated successfully", data=CalendarResponse.model_validate(obj).model_dump())


@router.post("/{calendar_id}/holidays", response_model=StandardResponse)
def add_holiday(calendar_id: UUID, body: HolidayCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.add_holiday(db, calendar_id, body)
    return StandardResponse(success=True, message="Holiday added successfully", data=CalendarResponse.model_validate(obj).model_dump())
