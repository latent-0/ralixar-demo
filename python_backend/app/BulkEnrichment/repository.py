from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified
from uuid import UUID
from app.models.bulk_enrichment_run import BulkEnrichmentRun


def create(db: Session, data: dict) -> BulkEnrichmentRun:
    obj = BulkEnrichmentRun(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get(db: Session, run_id: UUID) -> BulkEnrichmentRun | None:
    return db.query(BulkEnrichmentRun).filter(BulkEnrichmentRun.run_id == run_id).first()


def list_all(db: Session, organization_id: UUID, skip: int = 0, limit: int = 100) -> list[BulkEnrichmentRun]:
    return (
        db.query(BulkEnrichmentRun)
        .filter(BulkEnrichmentRun.organization_id == organization_id)
        .order_by(BulkEnrichmentRun.started_at.desc())
        .offset(skip).limit(limit).all()
    )


def update(db: Session, obj: BulkEnrichmentRun, data: dict, touch_rows: bool = False) -> BulkEnrichmentRun:
    for k, v in data.items():
        setattr(obj, k, v)
    if touch_rows:
        flag_modified(obj, "row_results")
    db.commit()
    db.refresh(obj)
    return obj
