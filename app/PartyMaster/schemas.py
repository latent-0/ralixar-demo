from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime
from decimal import Decimal
from uuid import UUID


class PartyBase(BaseModel):
    party_code: str
    party_name: str
    legal_name: Optional[str] = None
    roles: list[str]
    gstin: Optional[str] = None
    iec: Optional[str] = None
    pan: Optional[str] = None
    ad_code: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[dict[str, Any]] = None
    country_id: Optional[UUID] = None
    erp_references: Optional[dict[str, Any]] = None


class PartyCreate(PartyBase):
    pass


class PartyUpdate(BaseModel):
    party_name: Optional[str] = None
    legal_name: Optional[str] = None
    roles: Optional[list[str]] = None
    gstin: Optional[str] = None
    iec: Optional[str] = None
    pan: Optional[str] = None
    ad_code: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[dict[str, Any]] = None
    country_id: Optional[UUID] = None
    erp_references: Optional[dict[str, Any]] = None
    status: Optional[str] = None


class PartyResponse(PartyBase):
    party_id: UUID
    tenant_id: UUID
    organization_id: UUID
    identifier_verification: Optional[dict[str, Any]] = None
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class OwnershipLinkCreate(BaseModel):
    parent_party_id: UUID
    child_party_id: UUID
    relationship_type: str = "SUBSIDIARY"
    ownership_percent: Optional[Decimal] = None


class OwnershipLinkResponse(OwnershipLinkCreate):
    link_id: UUID
    created_at: datetime

    class Config:
        from_attributes = True
