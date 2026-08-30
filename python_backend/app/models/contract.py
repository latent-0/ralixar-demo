import uuid
from sqlalchemy import Column, String, Date, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.db.base import Base


class Contract(Base):
    """
    Immutable versioning: an amendment creates a new row via
    amended_from_contract_id; old row becomes SUPERSEDED. Consolidated:
    surcharges (JSONB list), free_time_terms (JSONB), and
    amendment_history (JSONB list, written at activate-time diff) replace
    the contract_surcharge / contract_amendment_log tables. Counterparty
    now points at the unified party_master.
    """
    __tablename__ = "contract"

    contract_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.organization_id", ondelete="CASCADE"), nullable=False, index=True)

    contract_code = Column(String(50), nullable=False, index=True)
    counterparty_party_id = Column(UUID(as_uuid=True), ForeignKey("party_master.party_id", ondelete="RESTRICT"), nullable=False, index=True)

    mode = Column(String(20), nullable=False)
    contract_type = Column(String(30))
    validity_from = Column(Date, nullable=False)
    validity_to = Column(Date, nullable=True)

    free_time_terms = Column(JSONB)
    surcharges = Column(JSONB, nullable=False, default=list)
    # [{"surcharge_code": "BAF", "surcharge_name": "...", "surcharge_type": "SURCHARGE|ACCESSORIAL",
    #   "applicability_rule": {...}, "rate_basis": "...", "rate_amount": "150.00",
    #   "currency": "USD", "effective_from": "...", "effective_to": null}]
    amendment_history = Column(JSONB, nullable=False, default=list)
    # [{"change_scope": "HEADER|RATE_LINE|SURCHARGE", "change_type": "ADDED|MODIFIED|REMOVED",
    #   "reference_key": "...", "old_payload": {...}, "new_payload": {...},
    #   "previous_contract_id": "..."}]

    version_label = Column(String(50))
    amended_from_contract_id = Column(UUID(as_uuid=True), ForeignKey("contract.contract_id", ondelete="SET NULL"), nullable=True)

    status = Column(String(20), nullable=False, default="DRAFT")
    activated_by = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    activated_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    counterparty = relationship("PartyMaster")
    amended_from = relationship("Contract", remote_side=[contract_id])
    rate_lines = relationship("ContractRateLine", back_populates="contract", cascade="all, delete-orphan")
