from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime, date
from decimal import Decimal
from uuid import UUID


class ItemCreate(BaseModel):
    item_code: str
    item_name: str
    item_description: Optional[str] = None
    category_id: Optional[UUID] = None
    brand: Optional[str] = None
    uqc: Optional[str] = None
    uom: Optional[str] = None
    net_weight: Optional[Decimal] = None
    gross_weight: Optional[Decimal] = None
    weight_uom: Optional[str] = None
    is_dangerous_good: bool = False
    dg_class: Optional[str] = None
    dg_un_number: Optional[str] = None


class ItemUpdate(BaseModel):
    item_name: Optional[str] = None
    item_description: Optional[str] = None
    category_id: Optional[UUID] = None
    brand: Optional[str] = None
    uqc: Optional[str] = None
    uom: Optional[str] = None
    net_weight: Optional[Decimal] = None
    gross_weight: Optional[Decimal] = None
    weight_uom: Optional[str] = None
    is_dangerous_good: Optional[bool] = None
    dg_class: Optional[str] = None
    dg_un_number: Optional[str] = None
    status: Optional[str] = None


class ItemResponse(BaseModel):
    item_id: UUID
    tenant_id: UUID
    organization_id: UUID
    item_code: str
    item_name: str
    item_description: Optional[str] = None
    category_id: Optional[UUID] = None
    brand: Optional[str] = None
    uqc: Optional[str] = None
    uom: Optional[str] = None
    net_weight: Optional[Decimal] = None
    gross_weight: Optional[Decimal] = None
    weight_uom: Optional[str] = None
    is_dangerous_good: bool
    dg_class: Optional[str] = None
    dg_un_number: Optional[str] = None
    composition: Optional[str] = None
    material: Optional[str] = None
    end_use: Optional[str] = None
    ai_proposals: list[dict[str, Any]]
    erp_mappings: list[dict[str, Any]]
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProposalCreate(BaseModel):
    attribute_type: str  # COMPOSITION, MATERIAL, END_USE
    proposed_value: str
    confidence_score: Optional[float] = None
    source_model: Optional[str] = None


class ProposalDecision(BaseModel):
    confirmed_value: Optional[str] = None  # confirm only; None = accept proposed_value


class ErpMappingCreate(BaseModel):
    mapping_type: str  # TENANT_PART_NUMBER, CUSTOMER_PART_NUMBER, SUPPLIER_PART_NUMBER
    part_number: str
    erp_system: Optional[str] = None
    external_party_id: Optional[UUID] = None
    is_primary: bool = False


class HsCodeCreate(BaseModel):
    jurisdiction_country_id: UUID
    hs_code: str
    hs_nomenclature_version: Optional[str] = None
    effective_from: date
    classification_basis: Optional[str] = None
    source: str = "MANUAL"
    confidence_score: Optional[Decimal] = None


class HsCodeResponse(HsCodeCreate):
    hs_history_id: UUID
    item_id: UUID
    effective_to: Optional[date] = None
    is_current: bool
    classified_by: Optional[UUID] = None
    created_at: datetime

    class Config:
        from_attributes = True
