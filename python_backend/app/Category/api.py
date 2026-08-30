from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from app.api.dependencies import get_db, get_current_user
from app.Category import service
from app.Category.schemas import CategoryCreate, CategoryUpdate, CategoryResponse
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()


@router.post("", response_model=StandardResponse)
def create_category(body: CategoryCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.create(db, body)
    return StandardResponse(success=True, message="Category created successfully", data=CategoryResponse.model_validate(obj).model_dump())


@router.get("", response_model=StandardResponse)
def list_categories(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    objs = service.list_all(db, skip, limit)
    return StandardResponse(success=True, message="Categories fetched successfully", data=[CategoryResponse.model_validate(o).model_dump() for o in objs])


@router.get("/{category_id}", response_model=StandardResponse)
def get_category(category_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.get(db, category_id)
    return StandardResponse(success=True, message="Category fetched successfully", data=CategoryResponse.model_validate(obj).model_dump())


@router.put("/{category_id}", response_model=StandardResponse)
def update_category(category_id: UUID, body: CategoryUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.update(db, category_id, body)
    return StandardResponse(success=True, message="Category updated successfully", data=CategoryResponse.model_validate(obj).model_dump())
