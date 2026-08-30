import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.db.base import Base


class PartyMaster(Base):
    """
    Consolidated E1-S1: single unified party entity replacing the old
    customer_master / supplier_master split. One row per legal party;
    roles is a JSONB array of what this party acts as for the tenant -
    e.g. ["CONSIGNEE", "VENDOR"], ["CHA"], ["CARRIER"], ["BANK"].

    Trade identifiers (GSTIN / IEC / PAN / AD code) are structurally
    validated in the service layer. NOTE: validation is structural +
    checksum only - it does NOT verify against GSTN/DGFT live registries.
    That caveat must be preserved in any docs.
    """
    __tablename__ = "party_master"
    __table_args__ = (
        UniqueConstraint("organization_id", "party_code", name="uq_party_org_code"),
    )

    party_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.organization_id", ondelete="CASCADE"), nullable=False, index=True)

    party_code = Column(String(50), nullable=False, index=True)
    party_name = Column(String(255), nullable=False)
    legal_name = Column(String(255))

    roles = Column(JSONB, nullable=False, default=list)
    # e.g. ["CONSIGNEE", "SHIPPER", "NOTIFY_PARTY", "CHA", "CARRIER",
    #       "VENDOR", "CUSTOMER", "BANK", "TRANSPORTER"]

    gstin = Column(String(15), index=True)
    iec = Column(String(10), index=True)
    pan = Column(String(10), index=True)
    ad_code = Column(String(20))
    identifier_verification = Column(JSONB)
    # Per-identifier verification state, e.g.
    # {"gstin": {"status": "STRUCTURALLY_VALID", "checked_at": "..."},
    #  "iec": {"status": "UNVERIFIED"}}

    email = Column(String(255))
    phone = Column(String(50))
    address = Column(JSONB)
    # {"line1": ..., "city": ..., "state": ..., "postal_code": ..., "country": "IN"}

    country_id = Column(UUID(as_uuid=True), ForeignKey("country_master.country_id", ondelete="SET NULL"), nullable=True)

    erp_references = Column(JSONB)
    # ERP sync references, e.g. {"SAP": "100234", "TALLY": "ACME-01"}

    status = Column(String(20), nullable=False, default="ACTIVE")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    tenant = relationship("Tenant")
    organization = relationship("Organization")
    country = relationship("CountryMaster")
    ownership_links = relationship(
        "PartyOwnershipLink",
        foreign_keys="PartyOwnershipLink.child_party_id",
        back_populates="child_party",
        cascade="all, delete-orphan",
    )
