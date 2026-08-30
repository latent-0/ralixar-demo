from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified
from uuid import UUID
from app.models.data_quality_score import DataQualityScore


def create(db: Session, data: dict) -> DataQualityScore:
    obj = DataQualityScore(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get_by_record(db: Session, master_type: str, record_id: UUID) -> DataQualityScore | None:
    return (
        db.query(DataQualityScore)
        .filter(DataQualityScore.master_type == master_type, DataQualityScore.record_id == record_id)
        .first()
    )


def list_all(db: Session, master_type: str | None = None, organization_id: UUID | None = None, skip: int = 0, limit: int = 100) -> list[DataQualityScore]:
    q = db.query(DataQualityScore)
    if master_type:
        q = q.filter(DataQualityScore.master_type == master_type)
    if organization_id:
        q = q.filter(DataQualityScore.organization_id == organization_id)
    return q.order_by(DataQualityScore.quality_score.asc()).offset(skip).limit(limit).all()


def update(db: Session, obj: DataQualityScore, data: dict) -> DataQualityScore:
    for k, v in data.items():
        setattr(obj, k, v)
    flag_modified(obj, "defects")
    db.commit()
    db.refresh(obj)
    return obj
