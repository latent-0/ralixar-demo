import uuid
from sqlalchemy import Column, String, DateTime, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.db.base import Base


class UqcMaster(Base):
    """
    Consolidated: tenant/ERP unit-string mappings live in unit_mappings
    (JSONB list) on the UQC row instead of a uqc_unit_mapping table.
    An unmappable unit still blocks the declaration (resolve = 404).
    """
    __tablename__ = "uqc_master"
    __table_args__ = (UniqueConstraint("country_pack_code", "uqc_code", name="uq_uqc_pack_code"),)

    uqc_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    uqc_code = Column(String(10), nullable=False, index=True)
    uqc_name = Column(String(100), nullable=False)
    country_pack_code = Column(String(20), nullable=False, index=True)

    unit_mappings = Column(JSONB, nullable=False, default=list)
    # [{"source_unit_code": "Kgs", "organization_id": null}]  null org = global default
    # [{"source_unit_code": "KILOGRAM", "organization_id": "..."}]  org-private mapping

    status = Column(String(20), nullable=False, default="ACTIVE")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
