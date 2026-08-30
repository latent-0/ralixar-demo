from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any, List

from app.api.dependencies import get_db, get_current_user
from app.models.user import User
from app.models.tenant_pack import TenantJurisdictionPack
from app.auth.schemas import StandardResponse
from app.packs.registry import pack_registry

router = APIRouter()

@router.get("/me/packs", response_model=StandardResponse)
def list_available_packs(current_user: User = Depends(get_current_user)):
    """List all global packs available in the platform registry."""
    if not current_user.tenant_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User does not belong to a tenant")

    # Get available packs from in-memory registry
    available = pack_registry.list_active_packs()
    data = [{"jurisdiction_code": code, "version": version} for code, version in available.items()]
    
    return StandardResponse(
        success=True,
        message="Fetched available packs",
        data=data
    )

@router.get("/me/packs/active", response_model=StandardResponse)
def list_active_tenant_packs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all packs installed and activated by this specific tenant."""
    if not current_user.tenant_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User does not belong to a tenant")

    packs = db.query(TenantJurisdictionPack).filter(
        TenantJurisdictionPack.tenant_id == current_user.tenant_id,
        TenantJurisdictionPack.is_active == True
    ).all()
    
    data = [{
        "jurisdiction_code": p.jurisdiction_code, 
        "version_pinned": p.version_pinned,
        "installed_at": p.installed_at.isoformat()
    } for p in packs]
    
    return StandardResponse(
        success=True,
        message="Fetched active tenant packs",
        data=data
    )

@router.post("/me/packs/{jurisdiction_code}/activate", response_model=StandardResponse)
def activate_pack(
    jurisdiction_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Install and activate a specific jurisdiction pack for the current tenant."""
    if not current_user.tenant_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User does not belong to a tenant")

    # Validate that the pack actually exists in the platform registry
    try:
        pack = pack_registry.get_pack(jurisdiction_code)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Pack {jurisdiction_code} not found in global registry.")

    # Check if already installed
    existing = db.query(TenantJurisdictionPack).filter(
        TenantJurisdictionPack.tenant_id == current_user.tenant_id,
        TenantJurisdictionPack.jurisdiction_code == jurisdiction_code
    ).first()

    if existing:
        existing.version_pinned = pack.version
        existing.is_active = True
        existing.installed_by = current_user.user_id
    else:
        new_pack = TenantJurisdictionPack(
            tenant_id=current_user.tenant_id,
            jurisdiction_code=jurisdiction_code,
            version_pinned=pack.version,
            is_active=True,
            installed_by=current_user.user_id
        )
        db.add(new_pack)
        
    db.commit()

    return StandardResponse(
        success=True,
        message=f"Pack {jurisdiction_code} activated at version {pack.version}",
        data={"jurisdiction_code": jurisdiction_code, "version": pack.version}
    )

@router.post("/me/packs/{jurisdiction_code}/deactivate", response_model=StandardResponse)
def deactivate_pack(
    jurisdiction_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Deactivate a jurisdiction pack for the current tenant."""
    if not current_user.tenant_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User does not belong to a tenant")

    existing = db.query(TenantJurisdictionPack).filter(
        TenantJurisdictionPack.tenant_id == current_user.tenant_id,
        TenantJurisdictionPack.jurisdiction_code == jurisdiction_code
    ).first()

    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Pack {jurisdiction_code} is not installed.")

    existing.is_active = False
    db.commit()

    return StandardResponse(
        success=True,
        message=f"Pack {jurisdiction_code} deactivated.",
        data={"jurisdiction_code": jurisdiction_code}
    )
