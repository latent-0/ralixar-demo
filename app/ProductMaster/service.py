from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.ProductMaster import repository as product_repo
from app.ProductMaster.schemas import ProductCreate, ProductUpdate
from app.models.ProductMaster import ProductMaster


def create_product(db: Session, product_in: ProductCreate, tenant_id: UUID) -> ProductMaster:
    existing_product = product_repo.get_product_by_code(db, product_code=product_in.product_code)
    if existing_product:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Product with this code already exists."
        )

    product_data = product_in.model_dump()
    product_data["tenant_id"] = tenant_id
    product_data["status"] = "ACTIVE"
    return product_repo.create_product(db, product_data)


def get_product(db: Session, product_id: UUID, tenant_id: UUID) -> ProductMaster:
    product = product_repo.get_product(db, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if product.tenant_id != tenant_id:
        raise HTTPException(status_code=403, detail="Not authorized to access this product")
    return product


def get_products(db: Session, tenant_id: UUID, skip: int = 0, limit: int = 100) -> list[ProductMaster]:
    return product_repo.get_products(db, tenant_id=tenant_id, skip=skip, limit=limit)


def update_product(db: Session, product_id: UUID, product_in: ProductUpdate, tenant_id: UUID) -> ProductMaster:
    db_product = get_product(db, product_id, tenant_id)
    update_data = product_in.model_dump(exclude_unset=True)
    return product_repo.update_product(db, db_product, update_data)