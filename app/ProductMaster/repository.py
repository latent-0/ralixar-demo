from sqlalchemy.orm import Session
from uuid import UUID
from app.models.ProductMaster import ProductMaster


def create_product(db: Session, product_data: dict) -> ProductMaster:
    db_product = ProductMaster(**product_data)
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product


def get_product(db: Session, product_id: UUID) -> ProductMaster | None:
    return db.query(ProductMaster).filter(ProductMaster.product_id == product_id).first()


def get_product_by_code(db: Session, product_code: str) -> ProductMaster | None:
    return db.query(ProductMaster).filter(ProductMaster.product_code == product_code).first()


def get_products(
    db: Session,
    tenant_id: UUID,
    skip: int = 0,
    limit: int = 100,
) -> list[ProductMaster]:
    return (
        db.query(ProductMaster)
        .filter(ProductMaster.tenant_id == tenant_id)
        .offset(skip)
        .limit(limit)
        .all()
    )


def update_product(db: Session, db_product: ProductMaster, update_data: dict) -> ProductMaster:
    for key, value in update_data.items():
        setattr(db_product, key, value)
    db.commit()
    db.refresh(db_product)
    return db_product