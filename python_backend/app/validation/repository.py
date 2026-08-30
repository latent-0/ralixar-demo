import uuid
from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.document import Document, DocumentValidation


class ValidationRepository:
    @staticmethod
    def get_document_by_id(
        db: Session, document_id: uuid.UUID, tenant_id: uuid.UUID
    ) -> Optional[Document]:
        return (
            db.query(Document)
            .filter(
                Document.document_id == document_id,
                Document.tenant_id == tenant_id,
            )
            .first()
        )

    @staticmethod
    def clear_document_validations(db: Session, document_id: uuid.UUID) -> None:
        db.query(DocumentValidation).filter(DocumentValidation.document_id == document_id).delete()
        db.commit()

    @staticmethod
    def create_validation(
        db: Session,
        document_id: uuid.UUID,
        validation_rule: str,
        severity: str,
        validation_result: str,
        remarks: str,
    ) -> DocumentValidation:
        val = DocumentValidation(
            document_id=document_id,
            validation_rule=validation_rule,
            severity=severity,
            validation_result=validation_result,
            remarks=remarks,
        )
        db.add(val)
        return val

    @staticmethod
    def get_validations_by_document_id(
        db: Session, document_id: uuid.UUID, tenant_id: uuid.UUID
    ) -> List[DocumentValidation]:
        doc = (
            db.query(Document)
            .filter(
                Document.document_id == document_id,
                Document.tenant_id == tenant_id,
            )
            .first()
        )
        if not doc:
            return []
        return (
            db.query(DocumentValidation)
            .filter(DocumentValidation.document_id == document_id)
            .order_by(DocumentValidation.validated_at.asc())
            .all()
        )
