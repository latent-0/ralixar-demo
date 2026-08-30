from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from app.api.dependencies import get_db, get_current_user
from app.CustomerMaster import service as customer_service
from app.CustomerMaster.schemas import CustomerCreate, CustomerUpdate, CustomerResponse
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()


@router.post("", response_model=StandardResponse)
def create_customer(
    customer_in: CustomerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    customer = customer_service.create_customer(db, customer_in, tenant_id=current_user.tenant_id)
    return StandardResponse(
        success=True,
        message="Customer created successfully",
        data=CustomerResponse.model_validate(customer).model_dump()
    )


@router.get("", response_model=StandardResponse)
def list_customers(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    customers = customer_service.get_customers(db, tenant_id=current_user.tenant_id, skip=skip, limit=limit)
    return StandardResponse(
        success=True,
        message="Customers fetched successfully",
        data=[CustomerResponse.model_validate(c).model_dump() for c in customers]
    )


@router.get("/{customer_id}", response_model=StandardResponse)
def get_customer(
    customer_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    customer = customer_service.get_customer(db, customer_id, tenant_id=current_user.tenant_id)
    return StandardResponse(
        success=True,
        message="Customer fetched successfully",
        data=CustomerResponse.model_validate(customer).model_dump()
    )


@router.put("/{customer_id}", response_model=StandardResponse)
def update_customer(
    customer_id: UUID,
    customer_in: CustomerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    updated_customer = customer_service.update_customer(db, customer_id, customer_in, tenant_id=current_user.tenant_id)
    return StandardResponse(
        success=True,
        message="Customer updated successfully",
        data=CustomerResponse.model_validate(updated_customer).model_dump()
    )