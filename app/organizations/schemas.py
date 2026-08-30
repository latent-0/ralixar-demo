from pydantic import BaseModel, constr, EmailStr, ConfigDict
from typing import Optional
from datetime import datetime
from uuid import UUID

class OrganizationBase(BaseModel):
    tenant_id: UUID
    organization_code: constr(min_length=3, max_length=50) # type: ignore
    organization_name: constr(min_length=3, max_length=100) # type: ignore
    gst_number: Optional[str] = None
    pan_number: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None

class OrganizationCreate(OrganizationBase):
    pass

class OrganizationUpdate(BaseModel):
    organization_name: Optional[str] = None
    gst_number: Optional[str] = None
    pan_number: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    status: Optional[str] = None

class OrganizationResponse(OrganizationBase):
    model_config = ConfigDict(from_attributes=True)

    organization_id: UUID
    status: str
    created_at: datetime
    updated_at: datetime
