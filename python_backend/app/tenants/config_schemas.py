from pydantic import BaseModel, Field
from typing import Dict, List, Optional
from datetime import datetime
from uuid import UUID

class BrandingConfig(BaseModel):
    primary_color: str = Field(default="#000000")
    logo_url: Optional[str] = None
    custom_domain: Optional[str] = None

class MLThresholds(BaseModel):
    document_extraction_confidence: float = Field(default=0.85, ge=0.0, le=1.0)
    classification_confidence: float = Field(default=0.90, ge=0.0, le=1.0)

class ApprovalPolicy(BaseModel):
    require_secondary_approval_above_value: Optional[float] = None
    auto_approve_below_value: Optional[float] = None

class TenantConfigPayload(BaseModel):
    """
    The strictly typed payload for a tenant's configuration.
    This ensures that while the DB uses flexible JSONB, the API rejects junk data.
    """
    branding: BrandingConfig = Field(default_factory=BrandingConfig)
    thresholds: MLThresholds = Field(default_factory=MLThresholds)
    approval_policies: ApprovalPolicy = Field(default_factory=ApprovalPolicy)
    decision_table_overrides: Dict[str, str] = Field(default_factory=dict)
    quiet_hours_start: Optional[str] = None
    quiet_hours_end: Optional[str] = None

class TenantConfigResponse(BaseModel):
    id: UUID
    tenant_id: UUID
    version: int
    config_data: TenantConfigPayload
    changed_by: Optional[UUID]
    created_at: datetime

    class Config:
        from_attributes = True

class TenantConfigHistorySummary(BaseModel):
    id: UUID
    version: int
    changed_by: Optional[UUID]
    created_at: datetime
    
    class Config:
        from_attributes = True
