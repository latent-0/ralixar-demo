from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.api.dependencies import get_db, get_current_user
from app.models.user import User
from app.models.tenant import Tenant
from app.auth.schemas import StandardResponse
from pydantic import BaseModel
from typing import Dict, Any

router = APIRouter()

class SsoConfigRequest(BaseModel):
    sso_config: Dict[str, Any]

class SecurityPolicyRequest(BaseModel):
    security_policy: Dict[str, Any]

@router.get("/me/settings", response_model=StandardResponse)
def get_tenant_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not current_user.tenant_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User does not belong to a tenant")

    tenant = db.query(Tenant).filter(Tenant.tenant_id == current_user.tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")

    return StandardResponse(
        success=True,
        message="Settings fetched successfully",
        data={
            "sso_config": tenant.sso_config,
            "security_policy": tenant.security_policy
        }
    )

@router.put("/me/settings/sso", response_model=StandardResponse)
def update_sso_config(
    request: SsoConfigRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not current_user.tenant_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User does not belong to a tenant")

    tenant = db.query(Tenant).filter(Tenant.tenant_id == current_user.tenant_id).first()
    tenant.sso_config = request.sso_config
    db.commit()

    return StandardResponse(
        success=True,
        message="SSO configuration updated successfully"
    )

@router.put("/me/settings/security", response_model=StandardResponse)
def update_security_policy(
    request: SecurityPolicyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not current_user.tenant_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User does not belong to a tenant")

    tenant = db.query(Tenant).filter(Tenant.tenant_id == current_user.tenant_id).first()
    tenant.security_policy = request.security_policy
    db.commit()

    return StandardResponse(
        success=True,
        message="Security policy updated successfully"
    )
