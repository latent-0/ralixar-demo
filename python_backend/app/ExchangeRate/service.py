from datetime import datetime, timezone, timedelta, date
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.ExchangeRate import repository as repo
from app.ExchangeRate.schemas import RateCreate
from app.models.exchange_rate import ExchangeRate

_VALID_RATE_TYPES = {"CBIC", "RBI"}


def create(db: Session, r_in: RateCreate, user_id: UUID) -> ExchangeRate:
    if r_in.rate_type not in _VALID_RATE_TYPES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="rate_type must be CBIC or RBI - they are never interchangeable.")
    if r_in.rate_type == "CBIC" and not r_in.notification_reference:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="CBIC rates require a notification_reference.")
    currency = r_in.currency_code.upper()

    # Immutable/supersede: close out the prior ACTIVE rate of the same type+currency.
    active = repo.get_active(db, r_in.rate_type, currency)
    if active is not None:
        if r_in.effective_from <= active.effective_from:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New rate's effective_from must be after the active rate's effective_from.")
        repo.update(db, active, {"status": "SUPERSEDED", "effective_to": r_in.effective_from - timedelta(days=1)})

    data = r_in.model_dump()
    data.update({"currency_code": currency, "status": "ACTIVE",
                 "published_by": user_id, "published_at": datetime.now(timezone.utc)})
    return repo.create(db, data)


def get(db: Session, rate_id: UUID) -> ExchangeRate:
    obj = repo.get(db, rate_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Exchange rate not found")
    return obj


def list_all(db: Session, rate_type: str | None = None, currency_code: str | None = None, skip: int = 0, limit: int = 100) -> list[ExchangeRate]:
    return repo.list_all(db, rate_type, currency_code.upper() if currency_code else None, skip, limit)


def resolve(db: Session, rate_type: str, currency_code: str, as_of: date) -> ExchangeRate:
    if rate_type not in _VALID_RATE_TYPES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="rate_type must be CBIC or RBI.")
    obj = repo.resolve_for_date(db, rate_type, currency_code.upper(), as_of)
    if not obj:
        # Hard 404 by design: a missing rate must block the declaration,
        # never silently fall back to a market rate.
        raise HTTPException(status_code=404, detail=f"No {rate_type} rate for {currency_code.upper()} is in force on {as_of}.")
    return obj
