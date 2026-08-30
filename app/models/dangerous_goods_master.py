import uuid
from sqlalchemy import Column, String, DateTime, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.db.base import Base


class DangerousGoodsMaster(Base):
    __tablename__ = "dangerous_goods_master"
    __table_args__ = (UniqueConstraint("country_pack_code", "un_number", name="uq_dg_pack_un_number"),)

    dg_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    un_number = Column(String(10), nullable=False, index=True)
    imdg_class = Column(String(10))
    iata_class = Column(String(10))
    packing_group = Column(String(5))
    proper_shipping_name = Column(String(255), nullable=False)
    msds_reference = Column(Text)
    segregation_flags = Column(JSONB)
    country_pack_code = Column(String(20), nullable=False, index=True)
    status = Column(String(20), nullable=False, default="ACTIVE")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
