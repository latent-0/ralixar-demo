from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from datetime import date
from typing import Optional
from app.api.dependencies import get_db, get_current_user
from app.Contract import service
from app.Contract.schemas import (
    ContractCreate, ContractAmend, ContractUpdate, ContractResponse,
    RateLineCreate, RateLineResponse, SurchargeCreate,
)
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()


@router.post("", response_model=StandardResponse)
def create_contract(body: ContractCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.create(db, body, tenant_id=current_user.tenant_id, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Contract created (DRAFT)", data=ContractResponse.model_validate(obj).model_dump())


@router.get("", response_model=StandardResponse)
def list_contracts(status: Optional[str] = None, skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    objs = service.list_all(db, organization_id=current_user.organization_id, status_filter=status, skip=skip, limit=limit)
    return StandardResponse(success=True, message="Contracts fetched successfully", data=[ContractResponse.model_validate(o).model_dump() for o in objs])


@router.get("/resolve", response_model=StandardResponse)
def resolve_contract(contract_code: str, as_of: date, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.resolve(db, organization_id=current_user.organization_id, contract_code=contract_code, as_of=as_of)
    return StandardResponse(success=True, message="Contract resolved successfully", data=ContractResponse.model_validate(obj).model_dump())


@router.get("/{contract_id}", response_model=StandardResponse)
def get_contract(contract_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.get(db, contract_id, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Contract fetched successfully", data=ContractResponse.model_validate(obj).model_dump())


@router.put("/{contract_id}", response_model=StandardResponse)
def update_contract(contract_id: UUID, body: ContractUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.update(db, contract_id, body, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Contract updated successfully", data=ContractResponse.model_validate(obj).model_dump())


@router.post("/{contract_id}/rate-lines", response_model=StandardResponse)
def add_rate_line(contract_id: UUID, body: RateLineCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.add_rate_line(db, contract_id, body, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Rate line added successfully", data=RateLineResponse.model_validate(obj).model_dump())


@router.get("/{contract_id}/rate-lines", response_model=StandardResponse)
def list_rate_lines(contract_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    objs = service.list_rate_lines(db, contract_id, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Rate lines fetched successfully", data=[RateLineResponse.model_validate(o).model_dump() for o in objs])


@router.post("/{contract_id}/surcharges", response_model=StandardResponse)
def add_surcharge(contract_id: UUID, body: SurchargeCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.add_surcharge(db, contract_id, body, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Surcharge added successfully", data=ContractResponse.model_validate(obj).model_dump())


@router.post("/{contract_id}/amend", response_model=StandardResponse)
def amend_contract(contract_id: UUID, body: ContractAmend, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.amend(db, contract_id, body, organization_id=current_user.organization_id, tenant_id=current_user.tenant_id)
    return StandardResponse(success=True, message="Amendment draft created - add rate lines/surcharges then activate", data=ContractResponse.model_validate(obj).model_dump())


@router.post("/{contract_id}/activate", response_model=StandardResponse)
def activate_contract(contract_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.activate(db, contract_id, organization_id=current_user.organization_id, user_id=current_user.user_id)
    return StandardResponse(success=True, message="Contract activated - amendment diff written to amendment_history", data=ContractResponse.model_validate(obj).model_dump())
