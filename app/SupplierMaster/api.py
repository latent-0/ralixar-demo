from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from app.api.dependencies import get_db, get_current_user
from app.SupplierMaster import service as supplier_service
from app.SupplierMaster.schemas import SupplierCreate, SupplierUpdate, SupplierResponse
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()


@router.post("", response_model=StandardResponse)
def create_supplier(
    supplier_in: SupplierCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    supplier = supplier_service.create_supplier(db, supplier_in, tenant_id=current_user.tenant_id)
    return StandardResponse(
        success=True,
        message="Supplier created successfully",
        data=SupplierResponse.model_validate(supplier).model_dump()
    )


@router.get("", response_model=StandardResponse)
def list_suppliers(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    suppliers = supplier_service.get_suppliers(db, tenant_id=current_user.tenant_id, skip=skip, limit=limit)
    return StandardResponse(
        success=True,
        message="Suppliers fetched successfully",
        data=[SupplierResponse.model_validate(s).model_dump() for s in suppliers]
    )


@router.get("/{supplier_id}", response_model=StandardResponse)
def get_supplier(
    supplier_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    supplier = supplier_service.get_supplier(db, supplier_id, tenant_id=current_user.tenant_id)
    return StandardResponse(
        success=True,
        message="Supplier fetched successfully",
        data=SupplierResponse.model_validate(supplier).model_dump()
    )


@router.put("/{supplier_id}", response_model=StandardResponse)
def update_supplier(
    supplier_id: UUID,
    supplier_in: SupplierUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    updated_supplier = supplier_service.update_supplier(db, supplier_id, supplier_in, tenant_id=current_user.tenant_id)
    return StandardResponse(
        success=True,
        message="Supplier updated successfully",
        data=SupplierResponse.model_validate(updated_supplier).model_dump()
    )