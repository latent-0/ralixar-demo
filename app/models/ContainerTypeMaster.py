import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Numeric, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base


class ContainerTypeMaster(Base):
    """
    E1-S8 AC3: ISO 6346 container size/type codes, used by gate OCR
    validation (R-1403, not yet built) to check-digit-verify scanned
    container numbers against known type codes. No country_pack_code -
    ISO 6346 is a genuine global standard, unlike UQC/DG which are
    jurisdiction-specific (AC5 only calls out calendars and DG as
    country-pack content, not this).
    """
    __tablename__ = "container_type_master"
    __table_args__ = (
        UniqueConstraint("iso_size_type_code", name="uq_container_iso_code"),
    )

    container_type_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    iso_size_type_code = Column(String(4), nullable=False, index=True)
    # 4-char ISO 6346 code, e.g. "22G1" (20ft general purpose)

    size_code = Column(String(10), nullable=False)
    # e.g. 20, 40, 45
    type_code = Column(String(10), nullable=False)
    # e.g. GP, HC, RF, OT, TK

    description = Column(String(255))
    max_gross_weight_kg = Column(Numeric(10, 2))
    tare_weight_kg = Column(Numeric(10, 2))

    status = Column(String(20), nullable=False, default="ACTIVE")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)