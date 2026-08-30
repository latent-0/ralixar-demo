from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified
from uuid import UUID
from app.models.working_calendar_master import WorkingCalendarMaster


def create(db: Session, data: dict) -> WorkingCalendarMaster:
    obj = WorkingCalendarMaster(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get(db: Session, calendar_id: UUID) -> WorkingCalendarMaster | None:
    return db.query(WorkingCalendarMaster).filter(WorkingCalendarMaster.calendar_id == calendar_id).first()


def get_by_code(db: Session, calendar_code: str) -> WorkingCalendarMaster | None:
    return db.query(WorkingCalendarMaster).filter(WorkingCalendarMaster.calendar_code == calendar_code).first()


def list_all(db: Session, country_pack_code: str | None = None, skip: int = 0, limit: int = 100) -> list[WorkingCalendarMaster]:
    q = db.query(WorkingCalendarMaster)
    if country_pack_code:
        q = q.filter(WorkingCalendarMaster.country_pack_code == country_pack_code)
    return q.offset(skip).limit(limit).all()


def update(db: Session, obj: WorkingCalendarMaster, data: dict, touch_holidays: bool = False) -> WorkingCalendarMaster:
    for k, v in data.items():
        setattr(obj, k, v)
    if touch_holidays:
        flag_modified(obj, "holidays")
    db.commit()
    db.refresh(obj)
    return obj
