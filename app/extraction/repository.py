import uuid
from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.document import Document, DocumentExtraction


class ExtractionRepository:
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
    def clear_document_extractions(db: Session, document_id: uuid.UUID) -> None:
        db.query(DocumentExtraction).filter(DocumentExtraction.document_id == document_id).delete()
        db.commit()

    @staticmethod
    def create_extraction(
        db: Session,
        document_id: uuid.UUID,
        page_id: Optional[uuid.UUID],
        field_category: str,
        extracted_field: str,
        extracted_value: Optional[str],
        confidence_score: Optional[float],
        extracted_by: str,
        verified_status: str,
        line_item_index: Optional[int] = None,
        bounding_box: Optional[dict] = None,
    ) -> DocumentExtraction:
        ext = DocumentExtraction(
            document_id=document_id,
            page_id=page_id,
            field_category=field_category,
            line_item_index=line_item_index,
            extracted_field=extracted_field,
            extracted_value=extracted_value,
            confidence_score=confidence_score,
            bounding_box=bounding_box,
            extracted_by=extracted_by,
            verified_status=verified_status,
        )
        db.add(ext)
        return ext

    @staticmethod
    def get_document_extractions(
        db: Session, document_id: uuid.UUID, tenant_id: uuid.UUID
    ) -> List[DocumentExtraction]:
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
            db.query(DocumentExtraction)
            .filter(DocumentExtraction.document_id == document_id)
            .order_by(
                DocumentExtraction.field_category.asc(),
                DocumentExtraction.line_item_index.asc().nullsfirst(),
            )
            .all()
        )

    @staticmethod
    def get_extraction_by_id(
        db: Session, extraction_id: uuid.UUID, document_id: uuid.UUID, tenant_id: uuid.UUID
    ) -> Optional[DocumentExtraction]:
        doc = (
            db.query(Document)
            .filter(
                Document.document_id == document_id,
                Document.tenant_id == tenant_id,
            )
            .first()
        )
        if not doc:
            return None
        return (
            db.query(DocumentExtraction)
            .filter(
                DocumentExtraction.extraction_id == extraction_id,
                DocumentExtraction.document_id == document_id,
            )
            .first()
        )
