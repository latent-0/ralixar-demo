from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.roles import repository as role_repo
from app.roles.schemas import RoleCreate, RoleUpdate
from app.models.role import Role

def create_role(db: Session, role_in: RoleCreate) -> Role:
    return role_repo.create_role(db, role_in.model_dump())

def get_role(db: Session, role_id: UUID) -> Role:
    role = role_repo.get_role(db, role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    return role

def get_roles(db: Session, tenant_id: UUID, skip: int = 0, limit: int = 100) -> list[Role]:
    return role_repo.get_roles_by_tenant(db, tenant_id, skip, limit)

def update_role(db: Session, role_id: UUID, role_in: RoleUpdate) -> Role:
    db_role = get_role(db, role_id)
    update_data = role_in.model_dump(exclude_unset=True)
    return role_repo.update_role(db, db_role, update_data)

def assign_roles(db: Session, user_id: UUID, role_ids: list[UUID], assigned_by: UUID):
    role_repo.assign_roles_to_user(db, user_id, role_ids, assigned_by)

def get_user_entitlements(db: Session, user_id: UUID) -> set[str]:
    roles = role_repo.get_user_roles(db, user_id)
    entitlements = set()
    for role in roles:
        if role.entitlements:
            entitlements.update(role.entitlements)
    return entitlements
