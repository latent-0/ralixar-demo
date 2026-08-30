from sqlalchemy.orm import Session
from uuid import UUID
from app.models.SupplierMaster import SupplierMaster


def create_supplier(db: Session, supplier_data: dict) -> SupplierMaster:
    db_supplier = SupplierMaster(**supplier_data)
    db.add(db_supplier)
    db.commit()
    db.refresh(db_supplier)
    return db_supplier


def get_supplier(db: Session, supplier_id: UUID) -> SupplierMaster | None:
    return db.query(SupplierMaster).filter(SupplierMaster.supplier_id == supplier_id).first()


def get_supplier_by_code(db: Session, supplier_code: str) -> SupplierMaster | None:
    return db.query(SupplierMaster).filter(SupplierMaster.supplier_code == supplier_code).first()


def get_suppliers(
    db: Session,
    tenant_id: UUID,
    skip: int = 0,
    limit: int = 100,
) -> list[SupplierMaster]:
    return (
        db.query(SupplierMaster)
        .filter(SupplierMaster.tenant_id == tenant_id)
        .offset(skip)
        .limit(limit)
        .all()
    )


def update_supplier(db: Session, db_supplier: SupplierMaster, update_data: dict) -> SupplierMaster:
    for key, value in update_data.items():
        setattr(db_supplier, key, value)
    db.commit()
    db.refresh(db_supplier)
    return db_supplier