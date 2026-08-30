import uuid
from sqlalchemy import Column, String, DateTime, Boolean, ForeignKey, Numeric, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.db.base import Base


class ItemMaster(Base):
    """
    Consolidated item master. product_master is dropped; AI attribute
    proposals live in ai_proposals (JSONB list) and ERP part-number
    mappings in erp_mappings (JSONB list) instead of separate tables.
    """
    __tablename__ = "item_master"
    __table_args__ = (UniqueConstraint("tenant_id", "item_code", name="uq_item_tenant_code"),)

    item_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.organization_id", ondelete="CASCADE"), nullable=False, index=True)

    item_code = Column(String(50), nullable=False, index=True)
    item_name = Column(String(255), nullable=False)
    item_description = Column(Text)
    category_id = Column(UUID(as_uuid=True), ForeignKey("category_master.category_id", ondelete="SET NULL"), nullable=True)
    brand = Column(String(100))

    uqc = Column(String(10))
    uom = Column(String(10))
    net_weight = Column(Numeric(12, 3))
    gross_weight = Column(Numeric(12, 3))
    weight_uom = Column(String(10))

    is_dangerous_good = Column(Boolean, nullable=False, default=False)
    dg_class = Column(String(10))
    dg_un_number = Column(String(10))

    composition = Column(Text)
    material = Column(Text)
    end_use = Column(Text)

    ai_proposals = Column(JSONB, nullable=False, default=list)
    # [{"proposal_id": "...", "attribute_type": "MATERIAL", "proposed_value": "...",
    #   "confidence_score": 0.87, "source_model": "...", "status": "PROPOSED|CONFIRMED|REJECTED",
    #   "confirmed_by": "...", "confirmed_at": "..."}]
    erp_mappings = Column(JSONB, nullable=False, default=list)
    # [{"mapping_type": "TENANT_PART_NUMBER", "part_number": "...", "erp_system": "SAP",
    #   "external_party_id": null, "is_primary": true}]

    status = Column(String(20), nullable=False, default="ACTIVE")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    category = relationship("CategoryMaster")
    hs_history = relationship("ItemHsCodeHistory", back_populates="item", cascade="all, delete-orphan")
