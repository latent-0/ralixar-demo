from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from app.api.dependencies import get_db, get_current_user
from app.tenants import service as tenant_service
from app.tenants.schemas import TenantCreate, TenantUpdate, TenantResponse
from app.auth.schemas import StandardResponse
from app.models.user import User
from app.models.tenant_config import TenantConfiguration
from app.tenants.config_schemas import TenantConfigPayload, TenantConfigResponse, TenantConfigHistorySummary

router = APIRouter()

# Note: In production, Tenant provisioning would be restricted to Platform Super Admins.

@router.post("", response_model=StandardResponse)
def create_tenant(
    tenant_in: TenantCreate, 
    db: Session = Depends(get_db)
    # current_user: User = Depends(get_current_user) # Disabled for MVP bootstrapping
):
    tenant = tenant_service.create_tenant(db, tenant_in)
    return StandardResponse(
        success=True,
        message="Tenant created successfully",
        data=TenantResponse.model_validate(tenant).model_dump()
    )

@router.get("", response_model=StandardResponse)
def list_tenants(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Depending on auth, might only return the tenant the user belongs to
    tenants = tenant_service.get_tenants(db, skip=skip, limit=limit)
    return StandardResponse(
        success=True,
        message="Tenants fetched successfully",
        data=[TenantResponse.model_validate(t).model_dump() for t in tenants]
    )

@router.get("/{tenant_id}", response_model=StandardResponse)
def get_tenant(
    tenant_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Verify user belongs to this tenant or is super-admin
    if current_user.tenant_id != tenant_id:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Not authorized to access this tenant")

    tenant = tenant_service.get_tenant(db, tenant_id)
    return StandardResponse(
        success=True,
        message="Tenant fetched successfully",
        data=TenantResponse.model_validate(tenant).model_dump()
    )

@router.put("/{tenant_id}", response_model=StandardResponse)
def update_tenant(
    tenant_id: UUID,
    tenant_in: TenantUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.tenant_id != tenant_id:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Not authorized to update this tenant")

    updated_tenant = tenant_service.update_tenant(db, tenant_id, tenant_in)
    return StandardResponse(
        success=True,
        message="Tenant updated successfully",
        data=TenantResponse.model_validate(updated_tenant).model_dump()
    )


# --- Tenant Configuration Versioning ---

@router.get("/{tenant_id}/config", response_model=StandardResponse)
def get_tenant_config(
    tenant_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Fetch the active (latest) configuration for a tenant."""
    config = db.query(TenantConfiguration).filter(
        TenantConfiguration.tenant_id == tenant_id
    ).order_by(TenantConfiguration.version.desc()).first()
    
    if not config:
        # Return a default empty config block if none exists
        return StandardResponse(success=True, message="No config found, using defaults", data=None)

    return StandardResponse(
        success=True, 
        message="Config fetched", 
        data=TenantConfigResponse.model_validate(config).model_dump()
    )

@router.get("/{tenant_id}/config/history", response_model=StandardResponse)
def get_tenant_config_history(
    tenant_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Fetch the version history of configurations."""
    history = db.query(TenantConfiguration).filter(
        TenantConfiguration.tenant_id == tenant_id
    ).order_by(TenantConfiguration.version.desc()).all()
    
    return StandardResponse(
        success=True, 
        message="History fetched", 
        data=[TenantConfigHistorySummary.model_validate(h).model_dump() for h in history]
    )

@router.post("/{tenant_id}/config", response_model=StandardResponse)
def save_tenant_config(
    tenant_id: UUID,
    payload: TenantConfigPayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Append a new version of the configuration."""
    latest = db.query(TenantConfiguration).filter(
        TenantConfiguration.tenant_id == tenant_id
    ).order_by(TenantConfiguration.version.desc()).first()
    
    new_version = (latest.version + 1) if latest else 1
    
    new_config = TenantConfiguration(
        tenant_id=tenant_id,
        version=new_version,
        config_data=payload.model_dump(mode='json'),
        changed_by=current_user.user_id
    )
    
    db.add(new_config)
    db.commit()
    db.refresh(new_config)
    
    return StandardResponse(
        success=True, 
        message=f"Configuration saved as Version {new_version}", 
        data=TenantConfigResponse.model_validate(new_config).model_dump()
    )

@router.post("/{tenant_id}/config/revert/{version}", response_model=StandardResponse)
def revert_tenant_config(
    tenant_id: UUID,
    version: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Revert to an older version by appending it as the newest version."""
    target_config = db.query(TenantConfiguration).filter(
        TenantConfiguration.tenant_id == tenant_id,
        TenantConfiguration.version == version
    ).first()
    
    if not target_config:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Target version not found")
        
    latest = db.query(TenantConfiguration).filter(
        TenantConfiguration.tenant_id == tenant_id
    ).order_by(TenantConfiguration.version.desc()).first()
    
    new_version = latest.version + 1
    
    # Create a new row cloning the target's config_data
    reverted_config = TenantConfiguration(
        tenant_id=tenant_id,
        version=new_version,
        config_data=target_config.config_data,
        changed_by=current_user.user_id
    )
    
    db.add(reverted_config)
    db.commit()
    db.refresh(reverted_config)
    
    return StandardResponse(
        success=True, 
        message=f"Reverted to Version {version}. New active is Version {new_version}", 
        data=TenantConfigResponse.model_validate(reverted_config).model_dump()
    )
