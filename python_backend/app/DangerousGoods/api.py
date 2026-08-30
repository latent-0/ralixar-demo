from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from typing import Optional
from app.api.dependencies import get_db, get_current_user
from app.DangerousGoods import service
from app.DangerousGoods.schemas import DgCreate, DgUpdate, DgResponse
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()


@router.post("", response_model=StandardResponse)
def create_dg(body: DgCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.create(db, body)
    return StandardResponse(success=True, message="Dangerous goods entry created", data=DgResponse.model_validate(obj).model_dump())


@router.get("", response_model=StandardResponse)
def list_dg(country_pack_code: Optional[str] = None, imdg_class: Optional[str] = None, skip: int = 0, limit: int = 200, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    objs = service.list_all(db, country_pack_code, imdg_class, skip, limit)
    return StandardResponse(success=True, message="Dangerous goods fetched successfully", data=[DgResponse.model_validate(o).model_dump() for o in objs])


@router.get("/{dg_id}", response_model=StandardResponse)
def get_dg(dg_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.get(db, dg_id)
    return StandardResponse(success=True, message="Dangerous goods entry fetched", data=DgResponse.model_validate(obj).model_dump())


@router.put("/{dg_id}", response_model=StandardResponse)
def update_dg(dg_id: UUID, body: DgUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.update(db, dg_id, body)
    return StandardResponse(success=True, message="Dangerous goods entry updated", data=DgResponse.model_validate(obj).model_dump())
