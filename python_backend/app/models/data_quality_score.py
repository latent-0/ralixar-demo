import uuid
from sqlalchemy import Column, String, DateTime, Numeric, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.db.base import Base


class DataQualityScore(Base):
    """Current-state quality score per record, upserted in place. Defects listed by name."""
    __tablename__ = "data_quality_score"
    __table_args__ = (UniqueConstraint("master_type", "record_id", name="uq_quality_score_record"),)

    score_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    master_type = Column(String(50), nullable=False, index=True)
    record_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    tenant_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    organization_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    quality_score = Column(Numeric(5, 2), nullable=False)
    defects = Column(JSONB)
    computed_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
