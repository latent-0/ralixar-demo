from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from app.api.dependencies import get_db, get_current_user
from app.Item import service
from app.Item.schemas import (
    ItemCreate, ItemUpdate, ItemResponse,
    ProposalCreate, ProposalDecision, ErpMappingCreate,
    HsCodeCreate, HsCodeResponse,
)
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()


@router.post("", response_model=StandardResponse)
def create_item(body: ItemCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.create_item(db, body, tenant_id=current_user.tenant_id, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Item created successfully", data=ItemResponse.model_validate(obj).model_dump())


@router.get("", response_model=StandardResponse)
def list_items(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    objs = service.get_items(db, organization_id=current_user.organization_id, skip=skip, limit=limit)
    return StandardResponse(success=True, message="Items fetched successfully", data=[ItemResponse.model_validate(o).model_dump() for o in objs])


@router.get("/{item_id}", response_model=StandardResponse)
def get_item(item_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.get_item(db, item_id, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Item fetched successfully", data=ItemResponse.model_validate(obj).model_dump())


@router.put("/{item_id}", response_model=StandardResponse)
def update_item(item_id: UUID, body: ItemUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.update_item(db, item_id, body, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Item updated successfully", data=ItemResponse.model_validate(obj).model_dump())


@router.post("/{item_id}/proposals", response_model=StandardResponse)
def add_proposal(item_id: UUID, body: ProposalCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.add_proposal(db, item_id, body, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Proposal added successfully", data=ItemResponse.model_validate(obj).model_dump())


@router.post("/{item_id}/proposals/{proposal_id}/confirm", response_model=StandardResponse)
def confirm_proposal(item_id: UUID, proposal_id: str, body: ProposalDecision, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.confirm_proposal(db, item_id, proposal_id, body, organization_id=current_user.organization_id, user_id=current_user.user_id)
    return StandardResponse(success=True, message="Proposal confirmed - value written to item", data=ItemResponse.model_validate(obj).model_dump())


@router.post("/{item_id}/proposals/{proposal_id}/reject", response_model=StandardResponse)
def reject_proposal(item_id: UUID, proposal_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.reject_proposal(db, item_id, proposal_id, organization_id=current_user.organization_id, user_id=current_user.user_id)
    return StandardResponse(success=True, message="Proposal rejected", data=ItemResponse.model_validate(obj).model_dump())


@router.post("/{item_id}/erp-mappings", response_model=StandardResponse)
def add_erp_mapping(item_id: UUID, body: ErpMappingCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.add_erp_mapping(db, item_id, body, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="ERP mapping added successfully", data=ItemResponse.model_validate(obj).model_dump())


@router.post("/{item_id}/hs-codes", response_model=StandardResponse)
def record_hs_code(item_id: UUID, body: HsCodeCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.record_hs_code(db, item_id, body, organization_id=current_user.organization_id, user_id=current_user.user_id)
    return StandardResponse(success=True, message="HS code recorded successfully", data=HsCodeResponse.model_validate(obj).model_dump())


@router.get("/{item_id}/hs-codes", response_model=StandardResponse)
def get_hs_history(item_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    objs = service.get_hs_history(db, item_id, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="HS code history fetched successfully", data=[HsCodeResponse.model_validate(o).model_dump() for o in objs])
