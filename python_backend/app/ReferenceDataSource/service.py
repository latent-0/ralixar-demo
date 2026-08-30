import uuid as uuid_lib
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.ReferenceDataSource import repository as repo
from app.ReferenceDataSource.schemas import SourceCreate, SourceUpdate, SyncRunCreate
from app.models.reference_data_source import ReferenceDataSource

_VALID_CATEGORIES = {"TARIFF", "RESTRICTED_PARTY", "REGULATORY", "EXCHANGE_RATE"}
_VALID_SYNC_STATUS = {"SUCCESS", "FAILED"}


def create(db: Session, s_in: SourceCreate) -> ReferenceDataSource:
    if s_in.source_category not in _VALID_CATEGORIES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"source_category must be one of {sorted(_VALID_CATEGORIES)}.")
    if repo.get_by_code(db, s_in.source_code):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Source code already exists.")
    data = s_in.model_dump()
    data.update({"status": "ACTIVE", "sync_telemetry": []})
    return repo.create(db, data)


def get(db: Session, source_id: UUID) -> ReferenceDataSource:
    obj = repo.get(db, source_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Reference data source not found")
    return obj


def list_all(db: Session, source_category: str | None = None, skip: int = 0, limit: int = 100) -> list[ReferenceDataSource]:
    return repo.list_all(db, source_category, skip, limit)


def list_health(db: Session) -> list[ReferenceDataSource]:
    # Health board = same rows; denormalized health fields carry the signal.
    return repo.list_all(db, None, 0, 1000)


def update(db: Session, source_id: UUID, s_in: SourceUpdate) -> ReferenceDataSource:
    obj = get(db, source_id)
    data = s_in.model_dump(exclude_unset=True)
    if "source_category" in data and data["source_category"] not in _VALID_CATEGORIES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"source_category must be one of {sorted(_VALID_CATEGORIES)}.")
    return repo.update(db, obj, data)


def record_sync(db: Session, source_id: UUID, run_in: SyncRunCreate, user_id: UUID) -> ReferenceDataSource:
    if run_in.status not in _VALID_SYNC_STATUS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"status must be one of {sorted(_VALID_SYNC_STATUS)}.")
    obj = get(db, source_id)
    telemetry = list(obj.sync_telemetry or [])
    entry = run_in.model_dump()
    for f in ("started_at", "completed_at", "sla_deadline"):
        if entry.get(f) is not None:
            entry[f] = entry[f].isoformat()
    entry["run_id"] = str(uuid_lib.uuid4())
    entry["triggered_by_user_id"] = str(user_id)
    telemetry.append(entry)

    updates: dict = {"sync_telemetry": telemetry}
    if run_in.status == "SUCCESS":
        updates.update({
            "last_successful_sync_at": run_in.completed_at or run_in.started_at,
            "last_sync_status": "SUCCESS",
            "is_stale": False,
            "consecutive_failures": 0,
        })
    else:
        failures = obj.consecutive_failures + 1
        updates.update({
            "last_sync_status": "FAILED",
            "consecutive_failures": failures,
            # Critical sources go stale immediately on failure; others after 3 consecutive failures.
            "is_stale": obj.is_critical or failures >= 3,
        })
    return repo.update(db, obj, updates, touch_telemetry=True)
