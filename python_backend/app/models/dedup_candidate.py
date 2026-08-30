import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Numeric, CheckConstraint, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.db.base import Base


class DedupCandidate(Base):
    """
    Generic polymorphic dedup across any master. Consolidated: the merge
    audit (survivor/merged/survivorship rules/reversible window) lives in
    merge_audit (JSONB) and correction training labels in
    correction_labels (JSONB list) on this row, instead of merge_record /
    correction_label tables. Reversal only flips audit flags - it cannot
    restore master data (documented limitation, unchanged).
    """
    __tablename__ = "dedup_candidate"
    __table_args__ = (CheckConstraint("record_a_id <> record_b_id", name="ck_dedup_distinct_records"),)

    candidate_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    master_type = Column(String(50), nullable=False, index=True)
    record_a_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    record_b_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    match_score = Column(Numeric(5, 4))
    evidence = Column(JSONB)

    status = Column(String(20), nullable=False, default="PENDING")
    reviewed_by = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)

    merge_audit = Column(JSONB, nullable=True)
    # {"survivor_record_id": "...", "merged_record_id": "...",
    #  "survivorship_rules": {...}, "merged_by": "...", "merged_at": "...",
    #  "reversible_until": "...", "is_reversed": false,
    #  "reversed_by": null, "reversed_at": null}
    correction_labels = Column(JSONB, nullable=False, default=list)
    # [{"correction_type": "MERGE", "record_id": "...", "before_value": {...},
    #   "after_value": {...}, "model_version": null, "corrected_by": "...",
    #   "corrected_at": "..."}]

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
