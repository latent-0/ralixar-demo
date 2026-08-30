from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from typing import Optional
from app.api.dependencies import get_db, get_current_user
from app.Uqc import service
from app.Uqc.schemas import UqcCreate, UqcUpdate, MappingCreate, UqcResponse
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()


@router.post("", response_model=StandardResponse)
def create_uqc(body: UqcCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.create(db, body)
    return StandardResponse(success=True, message="UQC created successfully", data=UqcResponse.model_validate(obj).model_dump())


@router.get("", response_model=StandardResponse)
def list_uqcs(country_pack_code: Optional[str] = None, skip: int = 0, limit: int = 200, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    objs = service.list_all(db, country_pack_code, skip, limit)
    return StandardResponse(success=True, message="UQCs fetched successfully", data=[UqcResponse.model_validate(o).model_dump() for o in objs])


@router.get("/resolve", response_model=StandardResponse)
def resolve_unit(source_unit_code: str, country_pack_code: str = "IN", db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.resolve(db, source_unit_code, organization_id=current_user.organization_id, country_pack_code=country_pack_code)
    return StandardResponse(success=True, message="Unit resolved to UQC successfully", data=UqcResponse.model_validate(obj).model_dump())


@router.get("/{uqc_id}", response_model=StandardResponse)
def get_uqc(uqc_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.get(db, uqc_id)
    return StandardResponse(success=True, message="UQC fetched successfully", data=UqcResponse.model_validate(obj).model_dump())


@router.put("/{uqc_id}", response_model=StandardResponse)
def update_uqc(uqc_id: UUID, body: UqcUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.update(db, uqc_id, body)
    return StandardResponse(success=True, message="UQC updated successfully", data=UqcResponse.model_validate(obj).model_dump())


@router.post("/{uqc_id}/mappings", response_model=StandardResponse)
def add_mapping(uqc_id: UUID, body: MappingCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.add_mapping(db, uqc_id, body, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Unit mapping added successfully", data=UqcResponse.model_validate(obj).model_dump())
