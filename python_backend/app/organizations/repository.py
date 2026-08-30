from sqlalchemy.orm import Session
from uuid import UUID
from app.models.organization import Organization

def create_organization(db: Session, org_data: dict) -> Organization:
    db_org = Organization(**org_data)
    db.add(db_org)
    db.commit()
    db.refresh(db_org)
    return db_org

def get_organization(db: Session, organization_id: UUID) -> Organization | None:
    return db.query(Organization).filter(Organization.organization_id == organization_id).first()

def get_organization_by_code(db: Session, tenant_id: UUID, organization_code: str) -> Organization | None:
    return db.query(Organization).filter(
        Organization.tenant_id == tenant_id,
        Organization.organization_code == organization_code
    ).first()

def get_organizations_by_tenant(db: Session, tenant_id: UUID, skip: int = 0, limit: int = 100) -> list[Organization]:
    return db.query(Organization).filter(Organization.tenant_id == tenant_id).offset(skip).limit(limit).all()

def update_organization(db: Session, db_org: Organization, update_data: dict) -> Organization:
    for key, value in update_data.items():
        setattr(db_org, key, value)
    db.commit()
    db.refresh(db_org)
    return db_org
