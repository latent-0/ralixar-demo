from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime, date
from decimal import Decimal
from uuid import UUID


class ContractCreate(BaseModel):
    contract_code: str
    counterparty_party_id: UUID
    mode: str  # OCEAN, AIR, ROAD
    contract_type: Optional[str] = None
    validity_from: date
    validity_to: Optional[date] = None
    free_time_terms: Optional[dict[str, Any]] = None
    version_label: Optional[str] = None


class ContractAmend(BaseModel):
    validity_from: date
    validity_to: Optional[date] = None
    free_time_terms: Optional[dict[str, Any]] = None
    version_label: Optional[str] = None


class ContractUpdate(BaseModel):
    contract_type: Optional[str] = None
    validity_to: Optional[date] = None
    free_time_terms: Optional[dict[str, Any]] = None
    version_label: Optional[str] = None


class ContractResponse(BaseModel):
    contract_id: UUID
    tenant_id: UUID
    organization_id: UUID
    contract_code: str
    counterparty_party_id: UUID
    mode: str
    contract_type: Optional[str] = None
    validity_from: date
    validity_to: Optional[date] = None
    free_time_terms: Optional[dict[str, Any]] = None
    surcharges: list[dict[str, Any]]
    amendment_history: list[dict[str, Any]]
    version_label: Optional[str] = None
    amended_from_contract_id: Optional[UUID] = None
    status: str
    activated_by: Optional[UUID] = None
    activated_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class RateLineCreate(BaseModel):
    origin_node_id: Optional[UUID] = None
    destination_node_id: Optional[UUID] = None
    commodity_category_id: Optional[UUID] = None
    equipment_type: Optional[str] = None
    rate_basis: str  # PER_CONTAINER, PER_KG, PER_CBM, FLAT
    rate_amount: Decimal
    currency: str
    effective_from: date
    effective_to: Optional[date] = None


class RateLineResponse(RateLineCreate):
    rate_line_id: UUID
    contract_id: UUID
    created_at: datetime

    class Config:
        from_attributes = True


class SurchargeCreate(BaseModel):
    surcharge_code: str
    surcharge_name: Optional[str] = None
    surcharge_type: str = "SURCHARGE"  # SURCHARGE, ACCESSORIAL
    applicability_rule: Optional[dict[str, Any]] = None
    rate_basis: Optional[str] = None
    rate_amount: Optional[Decimal] = None
    currency: Optional[str] = None
    effective_from: Optional[date] = None
    effective_to: Optional[date] = None
