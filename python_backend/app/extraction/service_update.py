import uuid
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.extraction.repository import ExtractionRepository
from app.models.document import DocumentExtraction
from app.models.user import User


class ExtractionUpdateService:
    @staticmethod
    def update_extraction(
        db: Session,
        document_id: uuid.UUID,
        extraction_id: uuid.UUID,
        corrected_value: str,
        current_user: User,
    ) -> DocumentExtraction:
        extraction = ExtractionRepository.get_extraction_by_id(
            db, extraction_id, document_id, current_user.tenant_id
        )
        if not extraction:
            raise HTTPException(status_code=404, detail="Extraction record not found")

        extraction.corrected_value = corrected_value
        extraction.verified_status = "HUMAN_VERIFIED"
        
        # Check if all extractions for this document are verified -> update Document status to VERIFIED
        document = extraction.document
        if document:
            all_exts = document.extractions
            if all(e.verified_status in ["HUMAN_VERIFIED", "AUTO_VERIFIED"] for e in all_exts):
                document.processing_status = "VERIFIED"

        db.commit()
        db.refresh(extraction)

        from app.core.audit import log_audit_event
        log_audit_event(
            db=db,
            tenant_id=current_user.tenant_id,
            user_id=current_user.user_id,
            module_name="extraction",
            action="EXTRACTION_HUMAN_VERIFIED",
            entity_name="document_extraction",
            entity_id=extraction.extraction_id,
        )

        return extraction

