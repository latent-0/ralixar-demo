import uuid
from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.document import Document, DocumentPage


class OCRRepository:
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
    def clear_document_pages(db: Session, document_id: uuid.UUID) -> None:
        db.query(DocumentPage).filter(DocumentPage.document_id == document_id).delete()
        db.commit()

    @staticmethod
    def create_document_page(
        db: Session,
        document_id: uuid.UUID,
        page_number: int,
        image_path: str,
        ocr_raw_text: str,
        bounding_box_data: dict,
        ocr_status: str = "COMPLETED",
    ) -> DocumentPage:
        page = DocumentPage(
            document_id=document_id,
            page_number=page_number,
            image_path=image_path,
            ocr_status=ocr_status,
            ocr_raw_text=ocr_raw_text,
            bounding_box_data=bounding_box_data,
        )
        db.add(page)
        return page

    @staticmethod
    def get_document_pages(
        db: Session, document_id: uuid.UUID, tenant_id: uuid.UUID
    ) -> List[DocumentPage]:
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
            db.query(DocumentPage)
            .filter(DocumentPage.document_id == document_id)
            .order_by(DocumentPage.page_number.asc())
            .all()
        )

    @staticmethod
    def get_page_by_number(
        db: Session, document_id: uuid.UUID, page_number: int, tenant_id: uuid.UUID
    ) -> Optional[DocumentPage]:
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
            db.query(DocumentPage)
            .filter(
                DocumentPage.document_id == document_id,
                DocumentPage.page_number == page_number,
            )
            .first()
        )
