import asyncio
import concurrent.futures
import uuid
from typing import Any, Dict, List
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.models.document import DocumentPage
from app.models.user import User
from app.ocr.factory import OCRProviderFactory
from app.ocr.repository import OCRRepository


class OCRService:
    @staticmethod
    def process_document_ocr(
        db: Session,
        document_id: uuid.UUID,
        current_user: User,
        provider_name: str = None,
    ) -> Dict[str, Any]:
        document = OCRRepository.get_document_by_id(db, document_id, current_user.tenant_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")

        provider = OCRProviderFactory.get_provider(provider_name)

        try:
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    with concurrent.futures.ThreadPoolExecutor() as pool:
                        ocr_result = pool.submit(asyncio.run, provider.extract_text(document.file_path)).result()
                else:
                    ocr_result = loop.run_until_complete(provider.extract_text(document.file_path))
            except Exception:
                ocr_result = asyncio.run(provider.extract_text(document.file_path))

            # Clear old pages if re-running OCR
            OCRRepository.clear_document_pages(db, document.document_id)

            # Insert Document Page records & save hybrid JSONB
            document.ocr_data = ocr_result.model_dump()

            created_pages = []
            for page in ocr_result.pages:
                doc_page = OCRRepository.create_document_page(
                    db=db,
                    document_id=document.document_id,
                    page_number=page.page_number,
                    image_path=document.file_path,
                    ocr_status="COMPLETED",
                    ocr_raw_text=page.raw_text,
                    bounding_box_data={
                        "confidence_score": page.confidence_score,
                        "bounding_boxes": page.bounding_boxes,
                        "token_count": len(page.tokens),
                        "tokens": [t.model_dump() for t in page.tokens],
                        "page_image": page.metadata.get("page_image") if page.metadata else None,
                    },
                )
                created_pages.append(doc_page)

            document.processing_status = "OCR_COMPLETED"
            db.commit()

            # Record in immutable audit log
            from app.core.audit import log_audit_event
            log_audit_event(
                db=db,
                tenant_id=current_user.tenant_id,
                user_id=current_user.user_id,
                module_name="ocr",
                action="OCR_PROCESSED",
                entity_name="document",
                entity_id=document.document_id,
            )

            return {
                "document_id": str(document.document_id),
                "provider": ocr_result.provider,
                "total_pages": len(ocr_result.pages),
                "status": "COMPLETED",
                "pages": created_pages,
            }

        except Exception as e:
            document.processing_status = "OCR_FAILED"
            db.commit()
            raise HTTPException(status_code=500, detail=f"OCR processing failed: {str(e)}")

    @staticmethod
    def get_document_pages(
        db: Session, document_id: uuid.UUID, current_user: User
    ) -> List[DocumentPage]:
        return OCRRepository.get_document_pages(db, document_id, current_user.tenant_id)

    @staticmethod
    def get_page_by_number(
        db: Session, document_id: uuid.UUID, page_number: int, current_user: User
    ) -> DocumentPage:
        page = OCRRepository.get_page_by_number(db, document_id, page_number, current_user.tenant_id)
        if not page:
            raise HTTPException(status_code=404, detail="Page not found")
        return page
