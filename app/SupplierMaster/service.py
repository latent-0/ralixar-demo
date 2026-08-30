from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.SupplierMaster import repository as supplier_repo
from app.SupplierMaster.schemas import SupplierCreate, SupplierUpdate
from app.models.SupplierMaster import SupplierMaster


def create_supplier(db: Session, supplier_in: SupplierCreate, tenant_id: UUID) -> SupplierMaster:
    existing_supplier = supplier_repo.get_supplier_by_code(db, supplier_code=supplier_in.supplier_code)
    if existing_supplier:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Supplier with this code already exists."
        )

    supplier_data = supplier_in.model_dump()
    supplier_data["tenant_id"] = tenant_id
    supplier_data["status"] = "ACTIVE"
    return supplier_repo.create_supplier(db, supplier_data)


def get_supplier(db: Session, supplier_id: UUID, tenant_id: UUID) -> SupplierMaster:
    supplier = supplier_repo.get_supplier(db, supplier_id)
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")
    if supplier.tenant_id != tenant_id:
        raise HTTPException(status_code=403, detail="Not authorized to access this supplier")
    return supplier


def get_suppliers(db: Session, tenant_id: UUID, skip: int = 0, limit: int = 100) -> list[SupplierMaster]:
    return supplier_repo.get_suppliers(db, tenant_id=tenant_id, skip=skip, limit=limit)


def update_supplier(db: Session, supplier_id: UUID, supplier_in: SupplierUpdate, tenant_id: UUID) -> SupplierMaster:
    db_supplier = get_supplier(db, supplier_id, tenant_id)
    update_data = supplier_in.model_dump(exclude_unset=True)
    return supplier_repo.update_supplier(db, db_supplier, update_data)