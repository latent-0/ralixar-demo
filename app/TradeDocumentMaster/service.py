from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.TradeDocumentMaster import repository as document_repo
from app.TradeDocumentMaster.schemas import TradeDocumentCreate, TradeDocumentUpdate
from app.models.TradeDocumentMaster import TradeDocumentMaster


def create_trade_document(db: Session, document_in: TradeDocumentCreate) -> TradeDocumentMaster:
    existing_document = document_repo.get_trade_document_by_code(db, document_code=document_in.document_code)
    if existing_document:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Trade document with this code already exists."
        )

    document_data = document_in.model_dump()
    document_data["status"] = "ACTIVE"
    return document_repo.create_trade_document(db, document_data)


def get_trade_document(db: Session, document_type_id: UUID) -> TradeDocumentMaster:
    document = document_repo.get_trade_document(db, document_type_id)
    if not document:
        raise HTTPException(status_code=404, detail="Trade document not found")
    return document


def get_trade_documents(db: Session, skip: int = 0, limit: int = 100) -> list[TradeDocumentMaster]:
    return document_repo.get_trade_documents(db, skip=skip, limit=limit)


def update_trade_document(db: Session, document_type_id: UUID, document_in: TradeDocumentUpdate) -> TradeDocumentMaster:
    db_document = get_trade_document(db, document_type_id)
    update_data = document_in.model_dump(exclude_unset=True)
    return document_repo.update_trade_document(db, db_document, update_data)