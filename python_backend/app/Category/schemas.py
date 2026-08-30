from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from uuid import UUID


class CategoryCreate(BaseModel):
    category_code: str
    category_name: str
    parent_category_id: Optional[UUID] = None


class CategoryUpdate(BaseModel):
    category_name: Optional[str] = None
    parent_category_id: Optional[UUID] = None
    status: Optional[str] = None


class CategoryResponse(CategoryCreate):
    category_id: UUID
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
