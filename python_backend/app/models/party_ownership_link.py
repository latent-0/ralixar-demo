import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Numeric, UniqueConstraint, CheckConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.base import Base


class PartyOwnershipLink(Base):
    """
    Consolidated E1-S1: ownership/hierarchy edges between parties -
    parent company -> subsidiary, group -> branch. One row per edge,
    so a party can have multiple parents (joint ventures) and the
    hierarchy is walkable in either direction.
    """
    __tablename__ = "party_ownership_links"
    __table_args__ = (
        UniqueConstraint("parent_party_id", "child_party_id", name="uq_ownership_edge"),
        CheckConstraint("parent_party_id <> child_party_id", name="ck_ownership_distinct"),
    )

    link_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    parent_party_id = Column(UUID(as_uuid=True), ForeignKey("party_master.party_id", ondelete="CASCADE"), nullable=False, index=True)
    child_party_id = Column(UUID(as_uuid=True), ForeignKey("party_master.party_id", ondelete="CASCADE"), nullable=False, index=True)

    relationship_type = Column(String(30), nullable=False, default="SUBSIDIARY")
    # SUBSIDIARY, BRANCH, GROUP_COMPANY, JOINT_VENTURE
    ownership_percent = Column(Numeric(5, 2))

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    parent_party = relationship("PartyMaster", foreign_keys=[parent_party_id])
    child_party = relationship("PartyMaster", foreign_keys=[child_party_id], back_populates="ownership_links")
