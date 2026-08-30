import uuid
from sqlalchemy import Column, String, DateTime, Integer, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.db.base import Base


class BulkEnrichmentRun(Base):
    """
    Consolidated: per-row results live in row_results (JSONB list) instead
    of a bulk_enrichment_run_item table. Counters kept denormalized for
    fast reads.
    """
    __tablename__ = "bulk_enrichment_runs"

    run_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.organization_id", ondelete="CASCADE"), nullable=False, index=True)

    source_file_name = Column(String(255))
    total_items = Column(Integer, nullable=False, default=0)
    classified_count = Column(Integer, nullable=False, default=0)
    needs_review_count = Column(Integer, nullable=False, default=0)
    unclassifiable_count = Column(Integer, nullable=False, default=0)

    row_results = Column(JSONB, nullable=False, default=list)
    # [{"raw_description": "...", "outcome": "CLASSIFIED|NEEDS_REVIEW|UNCLASSIFIABLE",
    #   "item_id": "...", "confidence_score": 0.91, "notes": null}]

    status = Column(String(20), nullable=False, default="RUNNING")
    triggered_by = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    started_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
