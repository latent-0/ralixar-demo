from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified
from uuid import UUID
from app.models.reference_data_source import ReferenceDataSource


def create(db: Session, data: dict) -> ReferenceDataSource:
    obj = ReferenceDataSource(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get(db: Session, source_id: UUID) -> ReferenceDataSource | None:
    return db.query(ReferenceDataSource).filter(ReferenceDataSource.source_id == source_id).first()


def get_by_code(db: Session, source_code: str) -> ReferenceDataSource | None:
    return db.query(ReferenceDataSource).filter(ReferenceDataSource.source_code == source_code).first()


def list_all(db: Session, source_category: str | None = None, skip: int = 0, limit: int = 100) -> list[ReferenceDataSource]:
    q = db.query(ReferenceDataSource)
    if source_category:
        q = q.filter(ReferenceDataSource.source_category == source_category)
    return q.offset(skip).limit(limit).all()


def update(db: Session, obj: ReferenceDataSource, data: dict, touch_telemetry: bool = False) -> ReferenceDataSource:
    for k, v in data.items():
        setattr(obj, k, v)
    if touch_telemetry:
        flag_modified(obj, "sync_telemetry")
    db.commit()
    db.refresh(obj)
    return obj
