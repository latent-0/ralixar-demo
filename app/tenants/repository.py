from sqlalchemy.orm import Session
from uuid import UUID
from app.models.tenant import Tenant

def create_tenant(db: Session, tenant_data: dict) -> Tenant:
    db_tenant = Tenant(**tenant_data)
    db.add(db_tenant)
    db.commit()
    db.refresh(db_tenant)
    return db_tenant

def get_tenant(db: Session, tenant_id: UUID) -> Tenant | None:
    return db.query(Tenant).filter(Tenant.tenant_id == tenant_id).first()

def get_tenant_by_code(db: Session, tenant_code: str) -> Tenant | None:
    return db.query(Tenant).filter(Tenant.tenant_code == tenant_code).first()

def get_tenants(db: Session, skip: int = 0, limit: int = 100) -> list[Tenant]:
    return db.query(Tenant).offset(skip).limit(limit).all()

def update_tenant(db: Session, db_tenant: Tenant, update_data: dict) -> Tenant:
    for key, value in update_data.items():
        setattr(db_tenant, key, value)
    db.commit()
    db.refresh(db_tenant)
    return db_tenant
