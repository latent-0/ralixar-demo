from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from datetime import date
from typing import Optional
from app.api.dependencies import get_db, get_current_user
from app.ExchangeRate import service
from app.ExchangeRate.schemas import RateCreate, RateResponse
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()


@router.post("", response_model=StandardResponse)
def create_rate(body: RateCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.create(db, body, user_id=current_user.user_id)
    return StandardResponse(success=True, message="Exchange rate published - prior active rate superseded", data=RateResponse.model_validate(obj).model_dump())


@router.get("", response_model=StandardResponse)
def list_rates(rate_type: Optional[str] = None, currency_code: Optional[str] = None, skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    objs = service.list_all(db, rate_type, currency_code, skip, limit)
    return StandardResponse(success=True, message="Exchange rates fetched successfully", data=[RateResponse.model_validate(o).model_dump() for o in objs])


@router.get("/resolve", response_model=StandardResponse)
def resolve_rate(rate_type: str, currency_code: str, as_of: date, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.resolve(db, rate_type, currency_code, as_of)
    return StandardResponse(success=True, message="Exchange rate resolved successfully", data=RateResponse.model_validate(obj).model_dump())


@router.get("/{rate_id}", response_model=StandardResponse)
def get_rate(rate_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.get(db, rate_id)
    return StandardResponse(success=True, message="Exchange rate fetched successfully", data=RateResponse.model_validate(obj).model_dump())
