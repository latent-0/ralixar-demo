import uuid
from datetime import datetime
from sqlalchemy import (
    Column,
    String,
    DateTime,
    ForeignKey,
    Integer,
    Float,
    Boolean,
    Text,
    JSON,
    func,
    UniqueConstraint,
    Index,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.base import Base


class SanctionsList(Base):
    """
    Master table of ingested international sanctions and denied party watchlists.
    e.g. OFAC_SDN, BIS_ENTITY, EU_CONSOLIDATED, UN_SANCTIONS, UK_HMT, MHA_DGFT
    """
    __tablename__ = "sanctions_lists"

    list_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    list_code = Column(String(50), nullable=False, unique=True, index=True)
    list_name = Column(String(255), nullable=False)
    issuing_authority = Column(String(100), nullable=False)
    jurisdiction = Column(String(50), nullable=False, default="GLOBAL")
    version = Column(String(50), nullable=False, default="1.0.0")
    source_url = Column(String(500), nullable=True)
    total_entries = Column(Integer, nullable=False, default=0)
    checksum = Column(String(64), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    published_date = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    entries = relationship("SanctionsEntry", back_populates="watchlist", cascade="all, delete-orphan")


class SanctionsEntry(Base):
    """
    Individual sanctioned entities, individuals, vessels, or aircraft.
    """
    __tablename__ = "sanctions_entries"

    entry_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    list_id = Column(UUID(as_uuid=True), ForeignKey("sanctions_lists.list_id", ondelete="CASCADE"), nullable=False, index=True)
    entity_type = Column(String(50), nullable=False, default="ENTITY")  # INDIVIDUAL, ENTITY, VESSEL, AIRCRAFT
    primary_name = Column(String(255), nullable=False, index=True)
    original_script_name = Column(String(255), nullable=True)
    transliterated_name = Column(String(255), nullable=True)
    nationality = Column(String(100), nullable=True)
    country_code = Column(String(10), nullable=True, index=True)
    programs = Column(JSON, nullable=True, default=list)  # e.g. ["RUSSIA-EO14024", "IRAN-EO13846"]
    identifiers = Column(JSON, nullable=True, default=dict)  # e.g. {"tax_id": "...", "passport": "...", "imo": "..."}
    addresses = Column(JSON, nullable=True, default=list)  # e.g. [{"country": "RU", "city": "Moscow", "street": "..."}]
    remarks = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    watchlist = relationship("SanctionsList", back_populates="entries")
    aliases = relationship("SanctionsAlias", back_populates="entry", cascade="all, delete-orphan")
    cases = relationship("ScreeningCase", back_populates="matched_entry")
    suppression_rules = relationship("SuppressionRule", back_populates="matched_entry")


class SanctionsAlias(Base):
    """
    Alternative names, AKAs, and transliterated spellings linked to a sanctioned entry.
    """
    __tablename__ = "sanctions_aliases"

    alias_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    entry_id = Column(UUID(as_uuid=True), ForeignKey("sanctions_entries.entry_id", ondelete="CASCADE"), nullable=False, index=True)
    alias_name = Column(String(255), nullable=False, index=True)
    alias_type = Column(String(50), nullable=False, default="A.K.A.")  # A.K.A., F.K.A., WEAK_ALIAS, STRONG_ALIAS
    original_script = Column(String(255), nullable=True)
    transliterated_name = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    entry = relationship("SanctionsEntry", back_populates="aliases")


class TenantScreeningConfig(Base):
    """
    Per-tenant calibrated matching thresholds, tolerances, and SLA parameters.
    """
    __tablename__ = "tenant_screening_configs"

    config_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    exact_match_threshold = Column(Float, nullable=False, default=1.0)
    fuzzy_match_threshold = Column(Float, nullable=False, default=0.85)
    phonetic_match_threshold = Column(Float, nullable=False, default=0.80)
    token_match_threshold = Column(Float, nullable=False, default=0.80)
    auto_hold_threshold = Column(Float, nullable=False, default=0.85)
    enable_phonetic = Column(Boolean, nullable=False, default=True)
    enable_transliteration = Column(Boolean, nullable=False, default=True)
    enable_token_embeddings = Column(Boolean, nullable=False, default=True)
    enable_50_percent_rule = Column(Boolean, nullable=False, default=True)
    sla_hours_warning = Column(Integer, nullable=False, default=24)
    sla_hours_escalation = Column(Integer, nullable=False, default=48)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    tenant = relationship("Tenant")


class ScreeningRecord(Base):
    """
    Provable point-in-time screening audit record.
    Captures snapshot of list versions used, match score, verdict, and hold status.
    """
    __tablename__ = "screening_records"

    screening_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.organization_id", ondelete="CASCADE"), nullable=False, index=True)
    party_name = Column(String(255), nullable=False, index=True)
    party_type = Column(String(50), nullable=False, default="COUNTERPARTY")  # BUYER, SHIPPER, CONSIGNEE, CARRIER, BANK, VESSEL
    country_code = Column(String(10), nullable=True, index=True)
    tax_id = Column(String(100), nullable=True)
    duns_number = Column(String(50), nullable=True)
    shipment_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.document_id", ondelete="SET NULL"), nullable=True, index=True)
    screening_type = Column(String(50), nullable=False, default="INTERACTIVE")  # INTERACTIVE, TRANSACTION, BATCH_DELTA, ONBOARDING
    overall_status = Column(String(50), nullable=False, default="CLEAN")  # CLEAN, POTENTIAL_MATCH, HARD_HIT
    hold_status = Column(String(50), nullable=False, default="NO_HOLD")  # NO_HOLD, ACTIVE_HOLD, RELEASED
    highest_match_score = Column(Float, nullable=False, default=0.0)
    match_count = Column(Integer, nullable=False, default=0)
    matched_entity_id = Column(UUID(as_uuid=True), ForeignKey("sanctions_entries.entry_id", ondelete="SET NULL"), nullable=True)
    list_versions_snapshot = Column(JSON, nullable=False, default=dict)
    screened_by = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    certificate_hash = Column(String(64), nullable=False, index=True)
    details = Column(JSON, nullable=True, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    tenant = relationship("Tenant")
    organization = relationship("Organization")
    screened_by_user = relationship("User", foreign_keys=[screened_by])
    document = relationship("Document", foreign_keys=[document_id])
    cases = relationship("ScreeningCase", back_populates="screening", cascade="all, delete-orphan")


class ScreeningCase(Base):
    """
    Adjudication cases created when screening triggers a hit exceeding calibrated threshold.
    """
    __tablename__ = "screening_cases"

    case_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    case_number = Column(String(50), nullable=False, unique=True, index=True)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)
    screening_id = Column(UUID(as_uuid=True), ForeignKey("screening_records.screening_id", ondelete="CASCADE"), nullable=False, index=True)
    matched_entry_id = Column(UUID(as_uuid=True), ForeignKey("sanctions_entries.entry_id", ondelete="CASCADE"), nullable=False, index=True)
    matched_entity_name = Column(String(255), nullable=False)
    match_score = Column(Float, nullable=False, default=0.0)
    match_reasons = Column(JSON, nullable=True, default=dict)
    case_priority = Column(String(50), nullable=False, default="MEDIUM")  # HIGH, MEDIUM, LOW (Learn-to-rank)
    case_status = Column(String(50), nullable=False, default="OPEN")  # OPEN, UNDER_REVIEW, ADJUDICATED, ESCALATED
    sla_due_at = Column(DateTime(timezone=True), nullable=True)
    is_sla_breached = Column(Boolean, nullable=False, default=False)
    assigned_to = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    tenant = relationship("Tenant")
    screening = relationship("ScreeningRecord", back_populates="cases")
    matched_entry = relationship("SanctionsEntry", back_populates="cases")
    assignee = relationship("User", foreign_keys=[assigned_to])
    dispositions = relationship("ScreeningDisposition", back_populates="case", cascade="all, delete-orphan")


class ScreeningDisposition(Base):
    """
    Formal adjudication decisions recorded by Compliance Officers with mandatory reasons.
    """
    __tablename__ = "screening_dispositions"

    disposition_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    case_id = Column(UUID(as_uuid=True), ForeignKey("screening_cases.case_id", ondelete="CASCADE"), nullable=False, index=True)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)
    disposition_type = Column(String(50), nullable=False)  # TRUE_MATCH, FALSE_POSITIVE, ESCALATED
    disposition_reason = Column(Text, nullable=False)
    adjudicated_by = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    adjudicated_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    hold_action_taken = Column(String(50), nullable=False, default="MAINTAIN_HOLD")  # RELEASE_HOLD, BLOCK_TRANSACTION, ESCALATE_LEGAL
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    case = relationship("ScreeningCase", back_populates="dispositions")
    tenant = relationship("Tenant")
    adjudicator = relationship("User", foreign_keys=[adjudicated_by])


class SuppressionRule(Base):
    """
    Suppression rules generated on FALSE_POSITIVE disposition to prevent redundant re-alerting.
    """
    __tablename__ = "suppression_rules"

    rule_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)
    party_name_normalized = Column(String(255), nullable=False, index=True)
    matched_entry_id = Column(UUID(as_uuid=True), ForeignKey("sanctions_entries.entry_id", ondelete="CASCADE"), nullable=False, index=True)
    reason = Column(Text, nullable=True)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    tenant = relationship("Tenant")
    matched_entry = relationship("SanctionsEntry", back_populates="suppression_rules")
    creator = relationship("User", foreign_keys=[created_by])


class EntityOwnership(Base):
    """
    Corporate shareholding graph links for the OFAC 50%-rule cumulative calculation (E4-S4).
    """
    __tablename__ = "entity_ownerships"

    ownership_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)
    parent_entity_name = Column(String(255), nullable=False, index=True)
    child_entity_name = Column(String(255), nullable=False, index=True)
    ownership_percentage = Column(Float, nullable=False)  # 0.0 to 100.0
    is_parent_sanctioned = Column(Boolean, nullable=False, default=False)
    matched_entry_id = Column(UUID(as_uuid=True), ForeignKey("sanctions_entries.entry_id", ondelete="SET NULL"), nullable=True)
    source = Column(String(100), nullable=False, default="CORPORATE_REGISTRY")
    is_verified = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    tenant = relationship("Tenant")
    matched_entry = relationship("SanctionsEntry")


class CountryEmbargoRule(Base):
    """
    Country-level comprehensive & sectoral embargo rules and risk indices (E4-S5).
    """
    __tablename__ = "country_embargo_rules"

    rule_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)
    country_code = Column(String(10), nullable=False, index=True)
    country_name = Column(String(100), nullable=False)
    embargo_type = Column(String(50), nullable=False, default="NONE")  # COMPREHENSIVE, SECTORAL, MILITARY_ONLY, NONE
    risk_score = Column(Integer, nullable=False, default=0)  # 0 to 100
    restricted_hs_chapters = Column(JSON, nullable=True, default=list)  # e.g. ["84", "85", "88", "93"]
    requires_end_user_certificate = Column(Boolean, nullable=False, default=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    tenant = relationship("Tenant")


class EndUseQuestionnaire(Base):
    """
    Digital End-Use / End-User certificates and SCOMET questionnaire submissions (E4-S5).
    """
    __tablename__ = "end_use_questionnaires"

    questionnaire_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)
    party_name = Column(String(255), nullable=False, index=True)
    shipment_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    form_version = Column(String(50), nullable=False, default="EUU-2026.1")
    end_user_category = Column(String(50), nullable=False, default="COMMERCIAL")  # COMMERCIAL, DUAL_USE, GOVERNMENT, DEFENSE
    military_end_use = Column(Boolean, nullable=False, default=False)
    wmd_nuclear_application = Column(Boolean, nullable=False, default=False)
    intended_use_description = Column(Text, nullable=True)
    status = Column(String(50), nullable=False, default="APPROVED")  # DRAFT, SUBMITTED, APPROVED, REJECTED, EXPIRED
    valid_until = Column(DateTime(timezone=True), nullable=True)
    submitted_by = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    tenant = relationship("Tenant")
    submitter = relationship("User", foreign_keys=[submitted_by])
