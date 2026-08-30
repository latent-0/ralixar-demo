from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from app.api.dependencies import get_db, get_current_user
from app.TradeDocumentMaster import service as document_service
from app.TradeDocumentMaster.schemas import TradeDocumentCreate, TradeDocumentUpdate, TradeDocumentResponse
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()


@router.post("", response_model=StandardResponse)
def create_trade_document(
    document_in: TradeDocumentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = document_service.create_trade_document(db, document_in)
    return StandardResponse(
        success=True,
        message="Trade document created successfully",
        data=TradeDocumentResponse.model_validate(document).model_dump()
    )


@router.get("", response_model=StandardResponse)
def list_trade_documents(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    documents = document_service.get_trade_documents(db, skip=skip, limit=limit)
    return StandardResponse(
        success=True,
        message="Trade documents fetched successfully",
        data=[TradeDocumentResponse.model_validate(d).model_dump() for d in documents]
    )


@router.get("/{document_type_id}", response_model=StandardResponse)
def get_trade_document(
    document_type_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = document_service.get_trade_document(db, document_type_id)
    return StandardResponse(
        success=True,
        message="Trade document fetched successfully",
        data=TradeDocumentResponse.model_validate(document).model_dump()
    )


@router.put("/{document_type_id}", response_model=StandardResponse)
def update_trade_document(
    document_type_id: UUID,
    document_in: TradeDocumentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    updated_document = document_service.update_trade_document(db, document_type_id, document_in)
    return StandardResponse(
        success=True,
        message="Trade document updated successfully",
        data=TradeDocumentResponse.model_validate(updated_document).model_dump()
    )