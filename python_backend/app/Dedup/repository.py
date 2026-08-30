from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified
from uuid import UUID
from app.models.dedup_candidate import DedupCandidate


def create(db: Session, data: dict) -> DedupCandidate:
    obj = DedupCandidate(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get(db: Session, candidate_id: UUID) -> DedupCandidate | None:
    return db.query(DedupCandidate).filter(DedupCandidate.candidate_id == candidate_id).first()


def get_open_for_pair(db: Session, master_type: str, record_a_id: UUID, record_b_id: UUID) -> DedupCandidate | None:
    return (
        db.query(DedupCandidate)
        .filter(DedupCandidate.master_type == master_type,
                DedupCandidate.status == "PENDING",
                ((DedupCandidate.record_a_id == record_a_id) & (DedupCandidate.record_b_id == record_b_id))
                | ((DedupCandidate.record_a_id == record_b_id) & (DedupCandidate.record_b_id == record_a_id)))
        .first()
    )


def list_all(db: Session, master_type: str | None = None, status: str | None = None, skip: int = 0, limit: int = 100) -> list[DedupCandidate]:
    q = db.query(DedupCandidate)
    if master_type:
        q = q.filter(DedupCandidate.master_type == master_type)
    if status:
        q = q.filter(DedupCandidate.status == status)
    return q.order_by(DedupCandidate.created_at.desc()).offset(skip).limit(limit).all()


def update(db: Session, obj: DedupCandidate, data: dict, jsonb_fields: set[str] | None = None) -> DedupCandidate:
    for k, v in data.items():
        setattr(obj, k, v)
    for f in (jsonb_fields or set()):
        flag_modified(obj, f)
    db.commit()
    db.refresh(obj)
    return obj
