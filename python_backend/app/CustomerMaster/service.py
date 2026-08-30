from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.CustomerMaster import repository as customer_repo
from app.CustomerMaster.schemas import CustomerCreate, CustomerUpdate
from app.models.CustomerMaster import CustomerMaster


def create_customer(db: Session, customer_in: CustomerCreate, tenant_id: UUID) -> CustomerMaster:
    existing_customer = customer_repo.get_customer_by_code(db, customer_code=customer_in.customer_code)
    if existing_customer:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Customer with this code already exists."
        )

    customer_data = customer_in.model_dump()
    customer_data["tenant_id"] = tenant_id
    customer_data["status"] = "ACTIVE"
    return customer_repo.create_customer(db, customer_data)


def get_customer(db: Session, customer_id: UUID, tenant_id: UUID) -> CustomerMaster:
    customer = customer_repo.get_customer(db, customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    if customer.tenant_id != tenant_id:
        raise HTTPException(status_code=403, detail="Not authorized to access this customer")
    return customer


def get_customers(db: Session, tenant_id: UUID, skip: int = 0, limit: int = 100) -> list[CustomerMaster]:
    return customer_repo.get_customers(db, tenant_id=tenant_id, skip=skip, limit=limit)


def update_customer(db: Session, customer_id: UUID, customer_in: CustomerUpdate, tenant_id: UUID) -> CustomerMaster:
    db_customer = get_customer(db, customer_id, tenant_id)
    update_data = customer_in.model_dump(exclude_unset=True)
    return customer_repo.update_customer(db, db_customer, update_data)