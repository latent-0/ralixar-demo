from sqlalchemy.orm import Session
from uuid import UUID
from app.models.CustomerMaster import CustomerMaster


def create_customer(db: Session, customer_data: dict) -> CustomerMaster:
    db_customer = CustomerMaster(**customer_data)
    db.add(db_customer)
    db.commit()
    db.refresh(db_customer)
    return db_customer


def get_customer(db: Session, customer_id: UUID) -> CustomerMaster | None:
    return db.query(CustomerMaster).filter(CustomerMaster.customer_id == customer_id).first()


def get_customer_by_code(db: Session, customer_code: str) -> CustomerMaster | None:
    return db.query(CustomerMaster).filter(CustomerMaster.customer_code == customer_code).first()


def get_customers(
    db: Session,
    tenant_id: UUID,
    skip: int = 0,
    limit: int = 100,
) -> list[CustomerMaster]:
    return (
        db.query(CustomerMaster)
        .filter(CustomerMaster.tenant_id == tenant_id)
        .offset(skip)
        .limit(limit)
        .all()
    )


def update_customer(db: Session, db_customer: CustomerMaster, update_data: dict) -> CustomerMaster:
    for key, value in update_data.items():
        setattr(db_customer, key, value)
    db.commit()
    db.refresh(db_customer)
    return db_customer