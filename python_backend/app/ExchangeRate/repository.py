from sqlalchemy.orm import Session
from uuid import UUID
from datetime import date
from app.models.exchange_rate import ExchangeRate


def create(db: Session, data: dict) -> ExchangeRate:
    obj = ExchangeRate(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get(db: Session, rate_id: UUID) -> ExchangeRate | None:
    return db.query(ExchangeRate).filter(ExchangeRate.rate_id == rate_id).first()


def get_active(db: Session, rate_type: str, currency_code: str) -> ExchangeRate | None:
    return (
        db.query(ExchangeRate)
        .filter(ExchangeRate.rate_type == rate_type,
                ExchangeRate.currency_code == currency_code,
                ExchangeRate.status == "ACTIVE")
        .first()
    )


def resolve_for_date(db: Session, rate_type: str, currency_code: str, as_of: date) -> ExchangeRate | None:
    return (
        db.query(ExchangeRate)
        .filter(ExchangeRate.rate_type == rate_type,
                ExchangeRate.currency_code == currency_code,
                ExchangeRate.effective_from <= as_of,
                (ExchangeRate.effective_to.is_(None)) | (ExchangeRate.effective_to >= as_of))
        .order_by(ExchangeRate.effective_from.desc())
        .first()
    )


def list_all(db: Session, rate_type: str | None = None, currency_code: str | None = None, skip: int = 0, limit: int = 100) -> list[ExchangeRate]:
    q = db.query(ExchangeRate)
    if rate_type:
        q = q.filter(ExchangeRate.rate_type == rate_type)
    if currency_code:
        q = q.filter(ExchangeRate.currency_code == currency_code)
    return q.order_by(ExchangeRate.effective_from.desc()).offset(skip).limit(limit).all()


def update(db: Session, obj: ExchangeRate, data: dict) -> ExchangeRate:
    for k, v in data.items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj
