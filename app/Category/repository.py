from sqlalchemy.orm import Session
from uuid import UUID
from app.models.category_master import CategoryMaster


def create(db: Session, data: dict) -> CategoryMaster:
    obj = CategoryMaster(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get(db: Session, category_id: UUID) -> CategoryMaster | None:
    return db.query(CategoryMaster).filter(CategoryMaster.category_id == category_id).first()


def get_by_code(db: Session, category_code: str) -> CategoryMaster | None:
    return db.query(CategoryMaster).filter(CategoryMaster.category_code == category_code).first()


def list_all(db: Session, skip: int = 0, limit: int = 100) -> list[CategoryMaster]:
    return db.query(CategoryMaster).offset(skip).limit(limit).all()


def update(db: Session, obj: CategoryMaster, data: dict) -> CategoryMaster:
    for k, v in data.items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj
