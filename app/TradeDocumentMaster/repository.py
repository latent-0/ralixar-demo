from sqlalchemy.orm import Session
from uuid import UUID
from app.models.TradeDocumentMaster import TradeDocumentMaster


def create_trade_document(db: Session, document_data: dict) -> TradeDocumentMaster:
    db_document = TradeDocumentMaster(**document_data)
    db.add(db_document)
    db.commit()
    db.refresh(db_document)
    return db_document


def get_trade_document(db: Session, document_type_id: UUID) -> TradeDocumentMaster | None:
    return (
        db.query(TradeDocumentMaster)
        .filter(TradeDocumentMaster.document_type_id == document_type_id)
        .first()
    )


def get_trade_document_by_code(db: Session, document_code: str) -> TradeDocumentMaster | None:
    return (
        db.query(TradeDocumentMaster)
        .filter(TradeDocumentMaster.document_code == document_code)
        .first()
    )


def get_trade_documents(db: Session, skip: int = 0, limit: int = 100) -> list[TradeDocumentMaster]:
    return db.query(TradeDocumentMaster).offset(skip).limit(limit).all()


def update_trade_document(db: Session, db_document: TradeDocumentMaster, update_data: dict) -> TradeDocumentMaster:
    for key, value in update_data.items():
        setattr(db_document, key, value)
    db.commit()
    db.refresh(db_document)
    return db_document