from pydantic import BaseModel, constr, EmailStr
from typing import Optional
from datetime import datetime
from uuid import UUID


class SupplierBase(BaseModel):
    supplier_code: constr(min_length=1, max_length=50)  # type: ignore
    supplier_name: constr(min_length=1, max_length=255)  # type: ignore
    supplier_type: Optional[str] = None
    gstin: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    country_id: Optional[UUID] = None


class SupplierCreate(SupplierBase):
    pass


class SupplierUpdate(BaseModel):
    supplier_name: Optional[str] = None
    supplier_type: Optional[str] = None
    gstin: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    country_id: Optional[UUID] = None
    status: Optional[str] = None


class SupplierResponse(SupplierBase):
    supplier_id: UUID
    tenant_id: UUID
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True