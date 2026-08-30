import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


# ============================================================================
# 1. Party & Transaction Screening Schemas (E4-S1)
# ============================================================================

class PartyScreenRequest(BaseModel):
    party_name: str = Field(..., min_length=2, description="Name of the party / entity to screen")
    party_type: str = Field(default="COUNTERPARTY", description="BUYER, SHIPPER, CONSIGNEE, CARRIER, BANK, VESSEL")
    country_code: Optional[str] = Field(None, max_length=10, description="ISO 2-letter country code")
    tax_id: Optional[str] = Field(None, description="Tax ID / Registration number / IEC / GSTIN")
    duns_number: Optional[str] = Field(None, description="DUNS 9-digit identifier")
    shipment_id: Optional[uuid.UUID] = Field(None, description="Optional linked shipment UUID")
    document_id: Optional[uuid.UUID] = Field(None, description="Optional linked document UUID")


class MatchDetailSchema(BaseModel):
    matched_entry_id: str
    matched_name: str
    list_code: str
    entity_type: str
    programs: List[str] = []
    overall_score: float
    match_tier: str
    exact_score: float = 0.0
    fuzzy_score: float = 0.0
    phonetic_score: float = 0.0
    token_score: float = 0.0
    is_hard_hit: bool = False
    nationality: Optional[str] = None
    country_code: Optional[str] = None
    identifiers: Dict[str, Any] = {}
    remarks: Optional[str] = None


class ScreeningResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    screening_id: uuid.UUID
    party_name: str
    party_type: str
    country_code: Optional[str] = None
    tax_id: Optional[str] = None
    shipment_id: Optional[uuid.UUID] = None
    document_id: Optional[uuid.UUID] = None
    screening_type: str
    overall_status: str  # CLEAN, POTENTIAL_MATCH, HARD_HIT
    hold_status: str     # NO_HOLD, ACTIVE_HOLD, RELEASED
    highest_match_score: float
    match_count: int
    matched_entity_id: Optional[uuid.UUID] = None
    list_versions_snapshot: Dict[str, str] = {}
    certificate_hash: str
    created_at: datetime
    matches: List[MatchDetailSchema] = []
    cases_opened: List[str] = []


class TransactionScreenRequest(BaseModel):
    shipment_id: Optional[uuid.UUID] = None
    document_id: Optional[uuid.UUID] = None
    destination_country: Optional[str] = None
    hs_codes: List[str] = []
    parties: List[PartyScreenRequest]


class TransactionScreenResponse(BaseModel):
    shipment_id: Optional[uuid.UUID] = None
    overall_hold_status: str  # NO_HOLD or ACTIVE_HOLD
    total_parties_screened: int
    clean_count: int
    potential_hit_count: int
    hard_hit_count: int
    embargo_check: Optional[Dict[str, Any]] = None
    results: List[ScreeningResultResponse]


# ============================================================================
# 2. Tenant Calibration Config Schemas
# ============================================================================

class TenantScreeningConfigSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    config_id: uuid.UUID
    tenant_id: uuid.UUID
    exact_match_threshold: float
    fuzzy_match_threshold: float
    phonetic_match_threshold: float
    token_match_threshold: float
    auto_hold_threshold: float
    enable_phonetic: bool
    enable_transliteration: bool
    enable_token_embeddings: bool
    enable_50_percent_rule: bool
    sla_hours_warning: int
    sla_hours_escalation: int
    updated_at: datetime


class TenantScreeningConfigUpdate(BaseModel):
    fuzzy_match_threshold: Optional[float] = Field(None, ge=0.5, le=1.0)
    phonetic_match_threshold: Optional[float] = Field(None, ge=0.5, le=1.0)
    token_match_threshold: Optional[float] = Field(None, ge=0.5, le=1.0)
    auto_hold_threshold: Optional[float] = Field(None, ge=0.5, le=1.0)
    enable_phonetic: Optional[bool] = None
    enable_transliteration: Optional[bool] = None
    enable_token_embeddings: Optional[bool] = None
    enable_50_percent_rule: Optional[bool] = None
    sla_hours_warning: Optional[int] = Field(None, ge=1, le=168)
    sla_hours_escalation: Optional[int] = Field(None, ge=1, le=336)


# ============================================================================
# 3. Adjudication & Case Management Schemas (E4-S3)
# ============================================================================

class CaseSummarySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    case_id: uuid.UUID
    case_number: str
    screening_id: uuid.UUID
    matched_entry_id: uuid.UUID
    matched_entity_name: str
    match_score: float
    case_priority: str  # HIGH, MEDIUM, LOW
    case_status: str    # OPEN, UNDER_REVIEW, ADJUDICATED, ESCALATED
    is_sla_breached: bool
    sla_due_at: Optional[datetime] = None
    assigned_to: Optional[uuid.UUID] = None
    created_at: datetime


class DispositionCreateRequest(BaseModel):
    disposition_type: str = Field(..., description="TRUE_MATCH, FALSE_POSITIVE, ESCALATED")
    disposition_reason: str = Field(..., min_length=5, description="Auditable compliance justification")
    hold_action_taken: Optional[str] = Field(default="RELEASE_HOLD", description="RELEASE_HOLD, BLOCK_TRANSACTION, ESCALATE_LEGAL")


class DispositionResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    disposition_id: uuid.UUID
    case_id: uuid.UUID
    disposition_type: str
    disposition_reason: str
    hold_action_taken: str
    adjudicated_by: Optional[uuid.UUID] = None
    adjudicated_at: datetime


class BulkDispositionRequest(BaseModel):
    case_ids: List[uuid.UUID]
    disposition_type: str
    disposition_reason: str


class SuppressionRuleSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    rule_id: uuid.UUID
    tenant_id: uuid.UUID
    party_name_normalized: str
    matched_entry_id: uuid.UUID
    reason: Optional[str] = None
    is_active: bool
    created_at: datetime


# ============================================================================
# 4. Watchlists & Delta Re-Screening Schemas (E4-S2)
# ============================================================================

class WatchlistEntryInput(BaseModel):
    entity_type: str = "ENTITY"
    primary_name: str
    original_script_name: Optional[str] = None
    transliterated_name: Optional[str] = None
    nationality: Optional[str] = None
    country_code: Optional[str] = None
    programs: List[str] = []
    identifiers: Dict[str, Any] = {}
    addresses: List[Dict[str, Any]] = []
    remarks: Optional[str] = None
    aliases: List[Dict[str, str]] = []


class WatchlistIngestRequest(BaseModel):
    list_code: str
    list_name: str
    issuing_authority: str
    jurisdiction: str = "GLOBAL"
    version: str
    source_url: Optional[str] = None
    entries: List[WatchlistEntryInput]


class DeltaRescreenResponse(BaseModel):
    list_code: str
    version: str
    total_parties_screened: int
    clean_count: int
    new_hits_detected: int
    cases_opened: int
    holds_placed_count: int
    execution_time_ms: float


# ============================================================================
# 5. Beneficial Ownership & 50%-Rule Schemas (E4-S4)
# ============================================================================

class OwnershipLinkCreate(BaseModel):
    parent_entity_name: str
    child_entity_name: str
    ownership_percentage: float = Field(..., gt=0.0, le=100.0)
    is_parent_sanctioned: bool = False
    source: str = "CORPORATE_REGISTRY"
    is_verified: bool = True


class OwnershipGraphResponse(BaseModel):
    target_entity: str
    total_sanctioned_ownership_pct: float
    is_blocked_by_50_percent_rule: bool
    status: str
    has_unverified_branch: bool
    contributing_sanctioned_parties: Dict[str, float]
    ownership_paths: List[Dict[str, Any]]
    rule_reference: str


# ============================================================================
# 6. Embargo & End-Use Questionnaire Schemas (E4-S5)
# ============================================================================

class EmbargoEvaluateRequest(BaseModel):
    country_code: str = Field(..., min_length=2, max_length=10)
    hs_codes: List[str] = []


class EndUseQuestionnaireCreate(BaseModel):
    party_name: str
    shipment_id: Optional[uuid.UUID] = None
    form_version: str = "EUU-2026.1"
    end_user_category: str = "COMMERCIAL"
    military_end_use: bool = False
    wmd_nuclear_application: bool = False
    intended_use_description: str
    valid_until: Optional[datetime] = None


class EndUseQuestionnaireResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    questionnaire_id: uuid.UUID
    party_name: str
    shipment_id: Optional[uuid.UUID] = None
    end_user_category: str
    military_end_use: bool
    wmd_nuclear_application: bool
    status: str
    valid_until: Optional[datetime] = None
    created_at: datetime
