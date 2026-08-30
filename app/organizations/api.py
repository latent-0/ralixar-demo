from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID
from app.api.dependencies import get_db, get_current_user
from app.organizations import service as org_service
from app.organizations.schemas import OrganizationCreate, OrganizationUpdate, OrganizationResponse
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()

@router.post("", response_model=StandardResponse)
def create_organization(
    org_in: OrganizationCreate, 
    db: Session = Depends(get_db)
):
    org = org_service.create_organization(db, org_in)
    return StandardResponse(
        success=True,
        message="Organization created successfully",
        data=OrganizationResponse.model_validate(org).model_dump()
    )

@router.get("", response_model=StandardResponse)
def list_organizations(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Only list organizations for the user's tenant
    orgs = org_service.get_organizations(db, tenant_id=current_user.tenant_id, skip=skip, limit=limit)
    return StandardResponse(
        success=True,
        message="Organizations fetched successfully",
        data=[OrganizationResponse.model_validate(o).model_dump() for o in orgs]
    )

@router.get("/{organization_id}", response_model=StandardResponse)
def get_organization(
    organization_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    org = org_service.get_organization(db, organization_id)
    if org.tenant_id != current_user.tenant_id:
        raise HTTPException(status_code=403, detail="Not authorized to access this organization")
        
    return StandardResponse(
        success=True,
        message="Organization fetched successfully",
        data=OrganizationResponse.model_validate(org).model_dump()
    )

@router.put("/{organization_id}", response_model=StandardResponse)
def update_organization(
    organization_id: UUID,
    org_in: OrganizationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    org = org_service.get_organization(db, organization_id)
    if org.tenant_id != current_user.tenant_id:
        raise HTTPException(status_code=403, detail="Not authorized to update this organization")
        
    updated_org = org_service.update_organization(db, organization_id, org_in)
    return StandardResponse(
        success=True,
        message="Organization updated successfully",
        data=OrganizationResponse.model_validate(updated_org).model_dump()
    )
