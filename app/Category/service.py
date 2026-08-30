from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.Category import repository as repo
from app.Category.schemas import CategoryCreate, CategoryUpdate
from app.models.category_master import CategoryMaster


def create(db: Session, data_in: CategoryCreate) -> CategoryMaster:
    if repo.get_by_code(db, data_in.category_code):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Category code already exists.")
    if data_in.parent_category_id is not None and not repo.get(db, data_in.parent_category_id):
        raise HTTPException(status_code=404, detail="parent_category_id does not exist.")
    data = data_in.model_dump()
    data["status"] = "ACTIVE"
    return repo.create(db, data)


def get(db: Session, category_id: UUID) -> CategoryMaster:
    obj = repo.get(db, category_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Category not found")
    return obj


def list_all(db: Session, skip: int = 0, limit: int = 100) -> list[CategoryMaster]:
    return repo.list_all(db, skip, limit)


def update(db: Session, category_id: UUID, data_in: CategoryUpdate) -> CategoryMaster:
    obj = get(db, category_id)
    data = data_in.model_dump(exclude_unset=True)
    if data.get("parent_category_id") == category_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="A category cannot be its own parent.")
    return repo.update(db, obj, data)
