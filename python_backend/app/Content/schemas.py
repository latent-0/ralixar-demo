from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime, date
from uuid import UUID


class ContentSetCreate(BaseModel):
    content_set_code: str
    content_set_name: str
    description: Optional[str] = None
    ownership_type: str  # OWNED, LICENSED
    licensor_name: Optional[str] = None
    licence_reference: Optional[str] = None
    licence_expiry_date: Optional[date] = None
    fallback_plan: Optional[str] = None
    refresh_sla_hours: Optional[int] = None
    source_authority: Optional[str] = None


class ContentSetUpdate(BaseModel):
    content_set_name: Optional[str] = None
    description: Optional[str] = None
    licensor_name: Optional[str] = None
    licence_reference: Optional[str] = None
    licence_expiry_date: Optional[date] = None
    fallback_plan: Optional[str] = None
    refresh_sla_hours: Optional[int] = None
    source_authority: Optional[str] = None
    status: Optional[str] = None


class ContentSetResponse(ContentSetCreate):
    content_set_id: UUID
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class VersionCreate(BaseModel):
    version_label: str
    effective_from: date
    publication_reference: Optional[str] = None
    publication_date: Optional[date] = None


class VersionUpdate(BaseModel):
    version_label: Optional[str] = None
    effective_from: Optional[date] = None
    publication_reference: Optional[str] = None
    publication_date: Optional[date] = None


class VersionResponse(BaseModel):
    content_version_id: UUID
    content_set_id: UUID
    version_label: str
    effective_from: date
    effective_to: Optional[date] = None
    publication_reference: Optional[str] = None
    publication_date: Optional[date] = None
    status: str
    published_by: Optional[UUID] = None
    published_at: Optional[datetime] = None
    diff_log: list[dict[str, Any]]
    refresh_telemetry: list[dict[str, Any]]
    created_at: datetime

    class Config:
        from_attributes = True


class ContentItemCreate(BaseModel):
    item_key: str
    payload: dict[str, Any]


class ContentItemResponse(ContentItemCreate):
    content_item_id: UUID
    content_version_id: UUID
    created_at: datetime

    class Config:
        from_attributes = True


class TelemetryCreate(BaseModel):
    triggered_by: str = "MANUAL"  # MANUAL, SCHEDULED
    status: str  # SUCCESS, FAILED
    started_at: datetime
    completed_at: Optional[datetime] = None
    sla_deadline: Optional[datetime] = None
    alert_raised: bool = False
    error_message: Optional[str] = None


class UsageCreate(BaseModel):
    consumer_type: str
    consumer_id: UUID


class UsageResponse(UsageCreate):
    usage_id: UUID
    content_version_id: UUID
    used_at: datetime

    class Config:
        from_attributes = True
