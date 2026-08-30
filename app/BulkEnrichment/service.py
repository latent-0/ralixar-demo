from datetime import datetime, timezone
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.BulkEnrichment import repository as repo
from app.BulkEnrichment.schemas import RunCreate, RowResultCreate
from app.models.bulk_enrichment_run import BulkEnrichmentRun

_OUTCOME_COUNTER = {
    "CLASSIFIED": "classified_count",
    "NEEDS_REVIEW": "needs_review_count",
    "UNCLASSIFIABLE": "unclassifiable_count",
}


def create_run(db: Session, run_in: RunCreate, tenant_id: UUID, organization_id: UUID, user_id: UUID) -> BulkEnrichmentRun:
    data = run_in.model_dump()
    data.update({"tenant_id": tenant_id, "organization_id": organization_id,
                 "triggered_by": user_id, "status": "RUNNING", "row_results": []})
    return repo.create(db, data)


def get_run(db: Session, run_id: UUID, organization_id: UUID) -> BulkEnrichmentRun:
    obj = repo.get(db, run_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Bulk enrichment run not found")
    if obj.organization_id != organization_id:
        raise HTTPException(status_code=403, detail="Not authorized to access this run")
    return obj


def list_runs(db: Session, organization_id: UUID, skip: int = 0, limit: int = 100) -> list[BulkEnrichmentRun]:
    return repo.list_all(db, organization_id, skip, limit)


def add_row_result(db: Session, run_id: UUID, row_in: RowResultCreate, organization_id: UUID) -> BulkEnrichmentRun:
    if row_in.outcome not in _OUTCOME_COUNTER:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"outcome must be one of {sorted(_OUTCOME_COUNTER)}.")
    obj = get_run(db, run_id, organization_id)
    if obj.status != "RUNNING":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Run is {obj.status}; rows can only be added while RUNNING.")
    rows = list(obj.row_results or [])
    entry = row_in.model_dump()
    if entry.get("item_id") is not None:
        entry["item_id"] = str(entry["item_id"])
    entry["recorded_at"] = datetime.now(timezone.utc).isoformat()
    rows.append(entry)
    counter = _OUTCOME_COUNTER[row_in.outcome]
    return repo.update(db, obj, {"row_results": rows, counter: getattr(obj, counter) + 1}, touch_rows=True)


def complete_run(db: Session, run_id: UUID, organization_id: UUID) -> BulkEnrichmentRun:
    obj = get_run(db, run_id, organization_id)
    if obj.status != "RUNNING":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Run is already {obj.status}.")
    return repo.update(db, obj, {"status": "COMPLETED", "completed_at": datetime.now(timezone.utc)})
