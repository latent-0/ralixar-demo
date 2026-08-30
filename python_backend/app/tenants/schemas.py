from pydantic import BaseModel, constr, ConfigDict
from typing import Optional
from datetime import datetime
from uuid import UUID

class TenantBase(BaseModel):
    tenant_code: constr(min_length=3, max_length=50) # type: ignore
    tenant_name: constr(min_length=3, max_length=100) # type: ignore
    tenant_type: str
    subscription_plan: str
    country_code: str
    default_language: str
    timezone: str

from pydantic import BaseModel, constr, EmailStr

class TenantCreate(TenantBase):
    admin_email: EmailStr
    admin_first_name: constr(min_length=1, max_length=100) # type: ignore
    admin_last_name: constr(min_length=1, max_length=100) # type: ignore
    admin_mobile: Optional[str] = None

class TenantUpdate(BaseModel):
    tenant_name: Optional[str] = None
    subscription_plan: Optional[str] = None
    status: Optional[str] = None
    default_language: Optional[str] = None
    timezone: Optional[str] = None

class TenantResponse(TenantBase):
    model_config = ConfigDict(from_attributes=True)

    tenant_id: UUID
    status: str
    created_at: datetime
    updated_at: datetime
