from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from uuid import UUID

class RoleBase(BaseModel):
    tenant_id: UUID
    role_name: str
    description: Optional[str] = None
    entitlements: List[str] = []

class RoleCreate(RoleBase):
    pass

class RoleUpdate(BaseModel):
    role_name: Optional[str] = None
    description: Optional[str] = None
    entitlements: Optional[List[str]] = None

class RoleResponse(RoleBase):
    role_id: UUID
    created_at: datetime

    class Config:
        from_attributes = True

class UserRoleAssign(BaseModel):
    role_ids: List[UUID]
