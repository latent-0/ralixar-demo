from datetime import date
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.WorkingCalendar import repository as repo
from app.WorkingCalendar.schemas import CalendarCreate, CalendarUpdate, HolidayCreate
from app.models.working_calendar_master import WorkingCalendarMaster


def create(db: Session, c_in: CalendarCreate) -> WorkingCalendarMaster:
    if repo.get_by_code(db, c_in.calendar_code):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Calendar code already exists.")
    data = c_in.model_dump()
    data.update({"status": "ACTIVE", "holidays": []})
    return repo.create(db, data)


def get(db: Session, calendar_id: UUID) -> WorkingCalendarMaster:
    obj = repo.get(db, calendar_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Working calendar not found")
    return obj


def list_all(db: Session, country_pack_code: str | None = None, skip: int = 0, limit: int = 100) -> list[WorkingCalendarMaster]:
    return repo.list_all(db, country_pack_code, skip, limit)


def update(db: Session, calendar_id: UUID, c_in: CalendarUpdate) -> WorkingCalendarMaster:
    obj = get(db, calendar_id)
    return repo.update(db, obj, c_in.model_dump(exclude_unset=True))


def add_holiday(db: Session, calendar_id: UUID, h_in: HolidayCreate) -> WorkingCalendarMaster:
    obj = get(db, calendar_id)
    holidays = list(obj.holidays or [])
    iso = h_in.holiday_date.isoformat()
    if any(h.get("holiday_date") == iso for h in holidays):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="A holiday already exists on this date.")
    holidays.append({"holiday_date": iso, "holiday_name": h_in.holiday_name})
    holidays.sort(key=lambda h: h["holiday_date"])
    return repo.update(db, obj, {"holidays": holidays}, touch_holidays=True)


def is_working_day(db: Session, calendar_id: UUID, check_date: date) -> dict:
    obj = get(db, calendar_id)
    # KNOWN LIMITATION: weekend logic is hardcoded Sat/Sun; country packs
    # with different weekends (e.g. Fri/Sat) are not yet supported.
    if check_date.weekday() >= 5:
        return {"date": check_date.isoformat(), "is_working_day": False, "reason": "WEEKEND"}
    for h in (obj.holidays or []):
        if h.get("holiday_date") == check_date.isoformat():
            return {"date": check_date.isoformat(), "is_working_day": False,
                    "reason": "HOLIDAY", "holiday_name": h.get("holiday_name")}
    return {"date": check_date.isoformat(), "is_working_day": True, "reason": None}
