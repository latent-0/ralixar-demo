from sqlalchemy.orm import Session
from uuid import UUID
from app.models.user import User

def create_user(db: Session, user_data: dict) -> User:
    db_user = User(**user_data)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def get_user(db: Session, user_id: UUID) -> User | None:
    return db.query(User).filter(User.user_id == user_id).first()

def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email).first()

def get_users_by_tenant(db: Session, tenant_id: UUID, skip: int = 0, limit: int = 100) -> list[User]:
    return db.query(User).filter(User.tenant_id == tenant_id).offset(skip).limit(limit).all()

def update_user(db: Session, db_user: User, update_data: dict) -> User:
    for key, value in update_data.items():
        setattr(db_user, key, value)
    db.commit()
    db.refresh(db_user)
    return db_user
