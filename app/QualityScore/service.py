from datetime import datetime, timezone
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.QualityScore import repository as repo
from app.QualityScore.schemas import ScoreUpsert
from app.models.data_quality_score import DataQualityScore


def upsert(db: Session, s_in: ScoreUpsert, tenant_id: UUID, organization_id: UUID) -> DataQualityScore:
    if not (0 <= s_in.quality_score <= 100):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="quality_score must be between 0 and 100.")
    existing = repo.get_by_record(db, s_in.master_type, s_in.record_id)
    if existing is not None:
        return repo.update(db, existing, {"quality_score": s_in.quality_score,
                                          "defects": s_in.defects,
                                          "computed_at": datetime.now(timezone.utc)})
    data = s_in.model_dump()
    data.update({"tenant_id": tenant_id, "organization_id": organization_id})
    return repo.create(db, data)


def get_by_record(db: Session, master_type: str, record_id: UUID) -> DataQualityScore:
    obj = repo.get_by_record(db, master_type, record_id)
    if not obj:
        raise HTTPException(status_code=404, detail="No quality score exists for this record.")
    return obj


def list_all(db: Session, master_type: str | None = None, organization_id: UUID | None = None, skip: int = 0, limit: int = 100) -> list[DataQualityScore]:
    return repo.list_all(db, master_type, organization_id, skip, limit)
