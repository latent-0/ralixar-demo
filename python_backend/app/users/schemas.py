from pydantic import BaseModel, EmailStr, UUID4, ConfigDict
from typing import Optional
from datetime import datetime

class UserBase(BaseModel):
    email: EmailStr
    first_name: str
    last_name: str
    employee_code: Optional[str] = None
    mobile: Optional[str] = None
    tenant_id: UUID4
    organization_id: UUID4

class UserCreate(UserBase):
    password: str

class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str

class UserUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    mobile: Optional[str] = None
    employee_code: Optional[str] = None
    user_status: Optional[str] = None

class UserResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID4
    user_status: str
    created_at: datetime
    updated_at: datetime
