from pydantic import BaseModel, constr, EmailStr
from typing import Optional
from datetime import datetime
from uuid import UUID


class CustomerBase(BaseModel):
    customer_code: constr(min_length=1, max_length=50)  # type: ignore
    customer_name: constr(min_length=1, max_length=255)  # type: ignore
    customer_type: Optional[str] = None
    gstin: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    country_id: Optional[UUID] = None


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(BaseModel):
    customer_name: Optional[str] = None
    customer_type: Optional[str] = None
    gstin: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    country_id: Optional[UUID] = None
    status: Optional[str] = None


class CustomerResponse(CustomerBase):
    customer_id: UUID
    tenant_id: UUID
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True