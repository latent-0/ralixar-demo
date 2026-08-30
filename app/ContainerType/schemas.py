from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from decimal import Decimal
from uuid import UUID


class ContainerTypeCreate(BaseModel):
    iso_size_type_code: str
    size_code: str
    type_code: str
    description: Optional[str] = None
    max_gross_weight_kg: Optional[Decimal] = None
    tare_weight_kg: Optional[Decimal] = None


class ContainerTypeUpdate(BaseModel):
    description: Optional[str] = None
    max_gross_weight_kg: Optional[Decimal] = None
    tare_weight_kg: Optional[Decimal] = None
    status: Optional[str] = None


class ContainerTypeResponse(BaseModel):
    container_type_id: UUID
    iso_size_type_code: str
    size_code: str
    type_code: str
    description: Optional[str] = None
    max_gross_weight_kg: Optional[Decimal] = None
    tare_weight_kg: Optional[Decimal] = None
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ContainerNumberValidateRequest(BaseModel):
    container_number: str
    # Full 11-character container number, e.g. "MSCU1234567"


class ContainerNumberValidateResponse(BaseModel):
    container_number: str
    is_valid: bool
    expected_check_digit: int
    provided_check_digit: Optional[int] = None
    detail: str