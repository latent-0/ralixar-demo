from sqlalchemy.orm import Session
from uuid import UUID
from app.models.role import Role, UserRole

def create_role(db: Session, role_data: dict) -> Role:
    db_role = Role(**role_data)
    db.add(db_role)
    db.commit()
    db.refresh(db_role)
    return db_role

def get_role(db: Session, role_id: UUID) -> Role | None:
    return db.query(Role).filter(Role.role_id == role_id).first()

def get_roles_by_tenant(db: Session, tenant_id: UUID, skip: int = 0, limit: int = 100) -> list[Role]:
    return db.query(Role).filter(Role.tenant_id == tenant_id).offset(skip).limit(limit).all()

def update_role(db: Session, db_role: Role, update_data: dict) -> Role:
    for key, value in update_data.items():
        setattr(db_role, key, value)
    db.commit()
    db.refresh(db_role)
    return db_role

def assign_roles_to_user(db: Session, user_id: UUID, role_ids: list[UUID], assigned_by: UUID) -> None:
    # First remove existing roles (simplified for MVP)
    db.query(UserRole).filter(UserRole.user_id == user_id).delete()
    
    # Assign new roles
    for role_id in role_ids:
        user_role = UserRole(user_id=user_id, role_id=role_id, assigned_by=assigned_by)
        db.add(user_role)
    
    db.commit()

def get_user_roles(db: Session, user_id: UUID) -> list[Role]:
    user_roles = db.query(UserRole).filter(UserRole.user_id == user_id).all()
    return [ur.role for ur in user_roles]
