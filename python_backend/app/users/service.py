from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.users import repository as user_repo
from app.users.schemas import UserCreate, UserUpdate
from app.core.security import get_password_hash
from app.models.user import User

def create_user(db: Session, user_in: UserCreate) -> User:
    existing_user = user_repo.get_user_by_email(db, email=user_in.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists."
        )
    
    user_data = user_in.model_dump()
    password = user_data.pop("password")
    user_data["password_hash"] = get_password_hash(password)
    user_data["user_status"] = "ACTIVE"
    
    return user_repo.create_user(db, user_data)

def get_user(db: Session, user_id: UUID) -> User:
    user = user_repo.get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

def get_users(db: Session, tenant_id: UUID, skip: int = 0, limit: int = 100) -> list[User]:
    return user_repo.get_users_by_tenant(db, tenant_id, skip, limit)

def update_user(db: Session, user_id: UUID, user_in: UserUpdate) -> User:
    db_user = get_user(db, user_id)
    update_data = user_in.model_dump(exclude_unset=True)
    return user_repo.update_user(db, db_user, update_data)
