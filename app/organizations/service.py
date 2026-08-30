from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.organizations import repository as org_repo
from app.organizations.schemas import OrganizationCreate, OrganizationUpdate
from app.models.organization import Organization

def create_organization(db: Session, org_in: OrganizationCreate) -> Organization:
    # Ensure organization_code is unique within the tenant
    existing_org = org_repo.get_organization_by_code(
        db, tenant_id=org_in.tenant_id, organization_code=org_in.organization_code
    )
    if existing_org:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Organization with this code already exists for this tenant."
        )
    
    org_data = org_in.model_dump()
    org_data["status"] = "ACTIVE"
    return org_repo.create_organization(db, org_data)

def get_organization(db: Session, organization_id: UUID) -> Organization:
    org = org_repo.get_organization(db, organization_id)
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    return org

def get_organizations(db: Session, tenant_id: UUID, skip: int = 0, limit: int = 100) -> list[Organization]:
    return org_repo.get_organizations_by_tenant(db, tenant_id, skip, limit)

def update_organization(db: Session, organization_id: UUID, org_in: OrganizationUpdate) -> Organization:
    db_org = get_organization(db, organization_id)
    update_data = org_in.model_dump(exclude_unset=True)
    return org_repo.update_organization(db, db_org, update_data)
