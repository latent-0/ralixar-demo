from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
from pydantic import BaseModel, Field
from typing import List, Optional
from app.api.dependencies import get_db, get_current_user
from app.users import service as user_service
from app.users.schemas import UserCreate
from app.models.user import User

router = APIRouter()

# --- Minimal SCIM 2.0 Schemas ---
class SCIMName(BaseModel):
    givenName: str
    familyName: str

class SCIMEmail(BaseModel):
    value: str
    primary: Optional[bool] = True

class SCIMUserCreate(BaseModel):
    schemas: List[str] = ["urn:ietf:params:scim:schemas:core:2.0:User"]
    userName: str  # maps to email usually
    name: SCIMName
    emails: List[SCIMEmail]

class SCIMUserResponse(BaseModel):
    schemas: List[str] = ["urn:ietf:params:scim:schemas:core:2.0:User"]
    id: UUID
    userName: str
    active: bool

# --- SCIM Endpoints ---
@router.post("/Users", response_model=SCIMUserResponse, status_code=status.HTTP_201_CREATED)
def scim_create_user(
    scim_user: SCIMUserCreate, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    SCIM 2.0 endpoint for User Provisioning.
    Translates SCIM payload into our internal UserCreate payload.
    """
    email = scim_user.emails[0].value if scim_user.emails else scim_user.userName
    
    internal_user_create = UserCreate(
        tenant_id=current_user.tenant_id,
        organization_id=current_user.organization_id,  # Defaulting to caller's org for MVP
        email=email,
        password="SCIM_PROVISIONED_DEFAULT_PASSWORD", # In reality, IdP handles auth
        first_name=scim_user.name.givenName,
        last_name=scim_user.name.familyName
    )
    
    # Use our existing internal service logic
    new_user = user_service.create_user(db, internal_user_create)
    
    return SCIMUserResponse(
        id=new_user.user_id,
        userName=new_user.email,
        active=new_user.user_status == "ACTIVE"
    )
