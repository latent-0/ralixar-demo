from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.api.dependencies import get_db, get_current_user
from app.models.user import User
from app.models.tenant import Tenant
from app.models.tenant_config import TenantConfiguration
from app.auth.schemas import StandardResponse
from pydantic import BaseModel
from typing import Dict, Any, List
import uuid

router = APIRouter()

class TenantConfigRequest(BaseModel):
    config_data: Dict[str, Any]

@router.get("/me/configurations/current", response_model=StandardResponse)
def get_current_configuration(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not current_user.tenant_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User does not belong to a tenant")

    # Fetch the latest version
    latest_config = db.query(TenantConfiguration)\
        .filter(TenantConfiguration.tenant_id == current_user.tenant_id)\
        .order_by(TenantConfiguration.version.desc())\
        .first()

    return StandardResponse(
        success=True,
        message="Current configuration fetched successfully",
        data={
            "version": latest_config.version if latest_config else 0,
            "config_data": latest_config.config_data if latest_config else {}
        }
    )

@router.post("/me/configurations", response_model=StandardResponse)
def create_configuration(
    request: TenantConfigRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not current_user.tenant_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User does not belong to a tenant")

    # Get the latest version to increment
    latest_config = db.query(TenantConfiguration)\
        .filter(TenantConfiguration.tenant_id == current_user.tenant_id)\
        .order_by(TenantConfiguration.version.desc())\
        .first()
        
    next_version = (latest_config.version + 1) if latest_config else 1

    new_config = TenantConfiguration(
        tenant_id=current_user.tenant_id,
        version=next_version,
        config_data=request.config_data,
        changed_by=current_user.user_id
    )
    
    db.add(new_config)
    db.commit()

    return StandardResponse(
        success=True,
        message=f"Configuration updated successfully to version {next_version}",
        data={"version": next_version}
    )

@router.get("/me/configurations/history", response_model=StandardResponse)
def get_configuration_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not current_user.tenant_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User does not belong to a tenant")

    history = db.query(TenantConfiguration)\
        .filter(TenantConfiguration.tenant_id == current_user.tenant_id)\
        .order_by(TenantConfiguration.version.desc())\
        .all()
        
    data = []
    for h in history:
        # Join with User table if we want the actual name, but for now we just return the user_id or handle it in BFF
        data.append({
            "version": h.version,
            "changed_by": str(h.changed_by) if h.changed_by else "System",
            "created_at": h.created_at.isoformat(),
            "config_data": h.config_data
        })

    return StandardResponse(
        success=True,
        message="Configuration history fetched successfully",
        data=data
    )

@router.post("/me/configurations/revert/{version}", response_model=StandardResponse)
def revert_configuration(
    version: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not current_user.tenant_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User does not belong to a tenant")

    # Find the target version
    target_config = db.query(TenantConfiguration)\
        .filter(TenantConfiguration.tenant_id == current_user.tenant_id)\
        .filter(TenantConfiguration.version == version)\
        .first()
        
    if not target_config:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Configuration version not found")

    # Get the latest version to increment
    latest_config = db.query(TenantConfiguration)\
        .filter(TenantConfiguration.tenant_id == current_user.tenant_id)\
        .order_by(TenantConfiguration.version.desc())\
        .first()
        
    next_version = (latest_config.version + 1) if latest_config else 1

    # Insert new row with old data
    reverted_config = TenantConfiguration(
        tenant_id=current_user.tenant_id,
        version=next_version,
        config_data=target_config.config_data,
        changed_by=current_user.user_id
    )
    
    db.add(reverted_config)
    db.commit()

    return StandardResponse(
        success=True,
        message=f"Successfully reverted to version {version} (saved as new version {next_version})",
        data={"version": next_version}
    )
