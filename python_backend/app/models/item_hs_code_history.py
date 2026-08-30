import uuid
from sqlalchemy import Column, String, Date, DateTime, Boolean, ForeignKey, Numeric, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.base import Base


class ItemHsCodeHistory(Base):
    """Append-only versioned HS codes per jurisdiction. Never overwritten."""
    __tablename__ = "item_hs_code_history"

    hs_history_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    item_id = Column(UUID(as_uuid=True), ForeignKey("item_master.item_id", ondelete="CASCADE"), nullable=False, index=True)
    jurisdiction_country_id = Column(UUID(as_uuid=True), ForeignKey("country_master.country_id"), nullable=False, index=True)

    hs_code = Column(String(20), nullable=False, index=True)
    hs_nomenclature_version = Column(String(20))
    effective_from = Column(Date, nullable=False)
    effective_to = Column(Date, nullable=True)
    classification_basis = Column(Text)
    source = Column(String(20), nullable=False, default="MANUAL")
    confidence_score = Column(Numeric(5, 4))
    is_current = Column(Boolean, nullable=False, default=True)

    classified_by = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    item = relationship("ItemMaster", back_populates="hs_history")
