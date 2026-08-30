from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from app.api.dependencies import get_db, get_current_user
from app.ProductMaster import service as product_service
from app.ProductMaster.schemas import ProductCreate, ProductUpdate, ProductResponse
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()


@router.post("", response_model=StandardResponse)
def create_product(
    product_in: ProductCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    product = product_service.create_product(db, product_in, tenant_id=current_user.tenant_id)
    return StandardResponse(
        success=True,
        message="Product created successfully",
        data=ProductResponse.model_validate(product).model_dump()
    )


@router.get("", response_model=StandardResponse)
def list_products(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    products = product_service.get_products(db, tenant_id=current_user.tenant_id, skip=skip, limit=limit)
    return StandardResponse(
        success=True,
        message="Products fetched successfully",
        data=[ProductResponse.model_validate(p).model_dump() for p in products]
    )


@router.get("/{product_id}", response_model=StandardResponse)
def get_product(
    product_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    product = product_service.get_product(db, product_id, tenant_id=current_user.tenant_id)
    return StandardResponse(
        success=True,
        message="Product fetched successfully",
        data=ProductResponse.model_validate(product).model_dump()
    )


@router.put("/{product_id}", response_model=StandardResponse)
def update_product(
    product_id: UUID,
    product_in: ProductUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    updated_product = product_service.update_product(db, product_id, product_in, tenant_id=current_user.tenant_id)
    return StandardResponse(
        success=True,
        message="Product updated successfully",
        data=ProductResponse.model_validate(updated_product).model_dump()
    )