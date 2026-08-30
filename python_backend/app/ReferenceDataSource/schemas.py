from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime
from uuid import UUID


class SourceCreate(BaseModel):
    source_code: str
    source_name: str
    source_category: str  # TARIFF, RESTRICTED_PARTY, REGULATORY, EXCHANGE_RATE
    country_pack_code: str
    is_critical: bool = False
    sync_sla_hours: Optional[int] = None
    sync_frequency: Optional[str] = None
    endpoint_reference: Optional[str] = None


class SourceUpdate(BaseModel):
    source_name: Optional[str] = None
    source_category: Optional[str] = None
    is_critical: Optional[bool] = None
    sync_sla_hours: Optional[int] = None
    sync_frequency: Optional[str] = None
    endpoint_reference: Optional[str] = None
    status: Optional[str] = None


class SyncRunCreate(BaseModel):
    triggered_by: str = "MANUAL"  # MANUAL, SCHEDULED
    status: str  # SUCCESS, FAILED
    records_processed: Optional[int] = None
    started_at: datetime
    completed_at: Optional[datetime] = None
    sla_deadline: Optional[datetime] = None
    alert_raised: bool = False
    triggered_rescreening: bool = False
    error_message: Optional[str] = None


class SourceResponse(BaseModel):
    source_id: UUID
    source_code: str
    source_name: str
    source_category: str
    country_pack_code: str
    is_critical: bool
    sync_sla_hours: Optional[int] = None
    sync_frequency: Optional[str] = None
    endpoint_reference: Optional[str] = None
    sync_telemetry: list[dict[str, Any]]
    last_successful_sync_at: Optional[datetime] = None
    last_sync_status: Optional[str] = None
    is_stale: bool
    consecutive_failures: int
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
