from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.Dedup import repository as repo
from app.Dedup.schemas import CandidateCreate, MergeRequest
from app.models.dedup_candidate import DedupCandidate

_VALID_MASTER_TYPES = {"PARTY_MASTER", "ITEM_MASTER", "NODE_MASTER", "CONTRACT", "UQC_MASTER"}


def create_candidate(db: Session, c_in: CandidateCreate) -> DedupCandidate:
    if c_in.master_type not in _VALID_MASTER_TYPES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"master_type must be one of {sorted(_VALID_MASTER_TYPES)}.")
    if c_in.record_a_id == c_in.record_b_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="record_a_id and record_b_id must be different records.")
    if repo.get_open_for_pair(db, c_in.master_type, c_in.record_a_id, c_in.record_b_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="A PENDING candidate for this record pair already exists.")
    data = c_in.model_dump()
    data.update({"status": "PENDING", "correction_labels": []})
    return repo.create(db, data)


def get(db: Session, candidate_id: UUID) -> DedupCandidate:
    obj = repo.get(db, candidate_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Dedup candidate not found")
    return obj


def list_all(db: Session, master_type: str | None = None, status_filter: str | None = None, skip: int = 0, limit: int = 100) -> list[DedupCandidate]:
    return repo.list_all(db, master_type, status_filter, skip, limit)


def merge(db: Session, candidate_id: UUID, m_in: MergeRequest, user_id: UUID) -> DedupCandidate:
    obj = get(db, candidate_id)
    if obj.status != "PENDING":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Candidate is {obj.status}; only PENDING can be merged.")
    if m_in.survivor_record_id not in (obj.record_a_id, obj.record_b_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="survivor_record_id must be one of the candidate's two records.")
    merged_id = obj.record_b_id if m_in.survivor_record_id == obj.record_a_id else obj.record_a_id
    now = datetime.now(timezone.utc)
    merge_audit = {
        "survivor_record_id": str(m_in.survivor_record_id),
        "merged_record_id": str(merged_id),
        "survivorship_rules": m_in.survivorship_rules,
        "merged_by": str(user_id),
        "merged_at": now.isoformat(),
        "reversible_until": (now + timedelta(days=m_in.reversible_days)).isoformat(),
        "is_reversed": False, "reversed_by": None, "reversed_at": None,
    }
    labels = list(obj.correction_labels or [])
    labels.append({"correction_type": "MERGE", "record_id": str(merged_id),
                   "before_value": {"status": "SEPARATE"}, "after_value": {"merged_into": str(m_in.survivor_record_id)},
                   "model_version": None, "corrected_by": str(user_id), "corrected_at": now.isoformat()})
    # NOTE: this records the merge decision + audit. Physically repointing
    # FKs / soft-deleting the merged master row is the caller's
    # responsibility per master type (e.g. node_master.merged_into_node_id).
    return repo.update(db, obj,
                       {"status": "MERGED", "reviewed_by": user_id, "reviewed_at": now,
                        "merge_audit": merge_audit, "correction_labels": labels},
                       jsonb_fields={"merge_audit", "correction_labels"})


def reject(db: Session, candidate_id: UUID, user_id: UUID) -> DedupCandidate:
    obj = get(db, candidate_id)
    if obj.status != "PENDING":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Candidate is {obj.status}; only PENDING can be rejected.")
    now = datetime.now(timezone.utc)
    labels = list(obj.correction_labels or [])
    labels.append({"correction_type": "NOT_A_DUPLICATE", "record_id": str(obj.record_b_id),
                   "before_value": {"candidate_pair": [str(obj.record_a_id), str(obj.record_b_id)]},
                   "after_value": {"decision": "REJECTED"},
                   "model_version": None, "corrected_by": str(user_id), "corrected_at": now.isoformat()})
    return repo.update(db, obj, {"status": "REJECTED", "reviewed_by": user_id, "reviewed_at": now,
                                 "correction_labels": labels},
                       jsonb_fields={"correction_labels"})


def reverse(db: Session, candidate_id: UUID, user_id: UUID) -> DedupCandidate:
    obj = get(db, candidate_id)
    if obj.status != "MERGED" or not obj.merge_audit:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only MERGED candidates can be reversed.")
    audit = dict(obj.merge_audit)
    if audit.get("is_reversed"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This merge has already been reversed.")
    now = datetime.now(timezone.utc)
    reversible_until = datetime.fromisoformat(audit["reversible_until"])
    if now > reversible_until:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Reversal window expired on {audit['reversible_until']}.")
    audit.update({"is_reversed": True, "reversed_by": str(user_id), "reversed_at": now.isoformat()})
    # DOCUMENTED LIMITATION (unchanged from the 40-table design): reversal
    # flips the audit flags only - it cannot restore master data that was
    # physically merged. Data restoration is a manual operation.
    return repo.update(db, obj, {"status": "MERGE_REVERSED", "merge_audit": audit},
                       jsonb_fields={"merge_audit"})
