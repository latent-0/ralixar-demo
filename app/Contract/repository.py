from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified
from uuid import UUID
from datetime import date
from app.models.contract import Contract
from app.models.contract_rate_line import ContractRateLine


def create(db: Session, data: dict) -> Contract:
    obj = Contract(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get(db: Session, contract_id: UUID) -> Contract | None:
    return db.query(Contract).filter(Contract.contract_id == contract_id).first()


def get_active_by_code(db: Session, organization_id: UUID, contract_code: str) -> Contract | None:
    return (
        db.query(Contract)
        .filter(Contract.organization_id == organization_id,
                Contract.contract_code == contract_code,
                Contract.status.in_(["DRAFT", "ACTIVE"]))
        .first()
    )


def list_all(db: Session, organization_id: UUID, status: str | None = None, skip: int = 0, limit: int = 100) -> list[Contract]:
    q = db.query(Contract).filter(Contract.organization_id == organization_id)
    if status:
        q = q.filter(Contract.status == status)
    return q.order_by(Contract.created_at.desc()).offset(skip).limit(limit).all()


def resolve_for_date(db: Session, organization_id: UUID, contract_code: str, as_of: date) -> Contract | None:
    return (
        db.query(Contract)
        .filter(Contract.organization_id == organization_id,
                Contract.contract_code == contract_code,
                Contract.status.in_(["ACTIVE", "SUPERSEDED"]),
                Contract.validity_from <= as_of,
                (Contract.validity_to.is_(None)) | (Contract.validity_to >= as_of))
        .order_by(Contract.validity_from.desc())
        .first()
    )


def update(db: Session, obj: Contract, data: dict, jsonb_fields: set[str] | None = None) -> Contract:
    for k, v in data.items():
        setattr(obj, k, v)
    for f in (jsonb_fields or set()):
        flag_modified(obj, f)
    db.commit()
    db.refresh(obj)
    return obj


def create_rate_line(db: Session, data: dict) -> ContractRateLine:
    obj = ContractRateLine(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def list_rate_lines(db: Session, contract_id: UUID) -> list[ContractRateLine]:
    return db.query(ContractRateLine).filter(ContractRateLine.contract_id == contract_id).all()
