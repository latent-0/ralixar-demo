import uuid
from typing import Optional
from sqlalchemy.orm import Session
from app.models.document import Document


class GenerationRepository:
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
    def create_generated_document(
        db: Session,
        tenant_id: uuid.UUID,
        organization_id: uuid.UUID,
        shipment_id: Optional[uuid.UUID],
        document_number: str,
        document_type_id: str,
        file_name: str,
        file_path: str,
        file_size: int,
        content_hash: str,
        uploaded_by: uuid.UUID,
        extracted_data: dict,
    ) -> Document:
        doc = Document(
            tenant_id=tenant_id,
            organization_id=organization_id,
            shipment_id=shipment_id,
            document_number=document_number,
            document_type_id=document_type_id,
            file_name=file_name,
            file_path=file_path,
            file_size=file_size,
            mime_type="application/pdf",
            content_hash=content_hash,
            intake_channel="SYSTEM_GENERATED",
            quarantine_status="CLEAN",
            processing_status="VERIFIED",
            uploaded_by=uploaded_by,
            extracted_data=extracted_data,
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)

        from app.core.audit import log_audit_event
        log_audit_event(
            db=db,
            tenant_id=tenant_id,
            user_id=uploaded_by,
            module_name="generation",
            action="TRADE_DOCUMENT_GENERATED",
            entity_name="document",
            entity_id=doc.document_id,
        )

        return doc
