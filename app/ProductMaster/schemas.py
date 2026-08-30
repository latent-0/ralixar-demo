from pydantic import BaseModel, constr
from typing import Optional
from datetime import datetime
from uuid import UUID


class ProductBase(BaseModel):
    product_code: constr(min_length=1, max_length=50)  # type: ignore
    product_name: constr(min_length=1, max_length=255)  # type: ignore
    product_description: Optional[str] = None
    hs_code: Optional[str] = None
    uom: Optional[str] = None
    category_id: Optional[UUID] = None
    brand: Optional[str] = None


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    product_name: Optional[str] = None
    product_description: Optional[str] = None
    hs_code: Optional[str] = None
    uom: Optional[str] = None
    category_id: Optional[UUID] = None
    brand: Optional[str] = None
    status: Optional[str] = None


class ProductResponse(ProductBase):
    product_id: UUID
    tenant_id: UUID
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True