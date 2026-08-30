from typing import List, Optional
from sqlalchemy.orm import Session
from uuid import UUID
from app.models.document import (
    Document,
    DocumentPage,
    DocumentExtraction,
    DocumentValidation,
    DocumentProcessingJob,
    DocumentVersion,
)
from app.models.audit_log import AuditLog

# --- Document Repository ---
def create_document(db: Session, document_data: dict) -> Document:
    document = Document(**document_data)
    db.add(document)
    db.commit()
    db.refresh(document)
    return document

def get_document_by_id(db: Session, document_id: UUID) -> Optional[Document]:
    return db.query(Document).filter(Document.document_id == document_id).first()

def get_document_by_hash(db: Session, tenant_id: UUID, content_hash: str) -> Optional[Document]:
    return db.query(Document).filter(
        Document.tenant_id == tenant_id,
        Document.content_hash == content_hash
    ).first()

def list_documents_by_tenant(
    db: Session,
    tenant_id: UUID,
    skip: int = 0,
    limit: int = 100,
    document_type_id: Optional[str] = None,
    processing_status: Optional[str] = None,
    quarantine_status: Optional[str] = None,
) -> List[Document]:
    query = db.query(Document).filter(Document.tenant_id == tenant_id)
    if document_type_id:
        query = query.filter(Document.document_type_id == document_type_id)
    if processing_status:
        query = query.filter(Document.processing_status == processing_status)
    if quarantine_status:
        query = query.filter(Document.quarantine_status == quarantine_status)
    return query.order_by(Document.created_at.desc()).offset(skip).limit(limit).all()

def update_document_status(db: Session, document_id: UUID, processing_status: str, quarantine_status: Optional[str] = None) -> Optional[Document]:
    doc = get_document_by_id(db, document_id)
    if doc:
        doc.processing_status = processing_status
        if quarantine_status:
            doc.quarantine_status = quarantine_status
        db.commit()
        db.refresh(doc)
    return doc

# --- Pages Repository ---
def create_document_page(db: Session, page_data: dict) -> DocumentPage:
    page = DocumentPage(**page_data)
    db.add(page)
    db.commit()
    db.refresh(page)
    return page

def get_pages_for_document(db: Session, document_id: UUID) -> List[DocumentPage]:
    return db.query(DocumentPage).filter(DocumentPage.document_id == document_id).order_by(DocumentPage.page_number.asc()).all()

# --- Extractions Repository ---
def create_extraction(db: Session, extraction_data: dict) -> DocumentExtraction:
    extraction = DocumentExtraction(**extraction_data)
    db.add(extraction)
    db.commit()
    db.refresh(extraction)
    return extraction

def get_extractions_by_document(db: Session, document_id: UUID) -> List[DocumentExtraction]:
    return db.query(DocumentExtraction).filter(DocumentExtraction.document_id == document_id).all()

def update_extraction_correction(db: Session, extraction_id: UUID, corrected_value: str, verified_status: str) -> Optional[DocumentExtraction]:
    ext = db.query(DocumentExtraction).filter(DocumentExtraction.extraction_id == extraction_id).first()
    if ext:
        ext.corrected_value = corrected_value
        ext.verified_status = verified_status
        db.commit()
        db.refresh(ext)
    return ext

# --- Validations Repository ---
def create_validation(db: Session, validation_data: dict) -> DocumentValidation:
    validation = DocumentValidation(**validation_data)
    db.add(validation)
    db.commit()
    db.refresh(validation)
    return validation

def get_validations_by_document(db: Session, document_id: UUID) -> List[DocumentValidation]:
    return db.query(DocumentValidation).filter(DocumentValidation.document_id == document_id).all()

# --- Processing Jobs Repository ---
def create_processing_job(db: Session, job_data: dict) -> DocumentProcessingJob:
    job = DocumentProcessingJob(**job_data)
    db.add(job)
    db.commit()
    db.refresh(job)
    return job

def get_jobs_by_document(db: Session, document_id: UUID) -> List[DocumentProcessingJob]:
    return db.query(DocumentProcessingJob).filter(DocumentProcessingJob.document_id == document_id).order_by(DocumentProcessingJob.created_at.desc()).all()

# --- Audit / Chain of Custody Repository ---
def log_document_audit(
    db: Session,
    tenant_id: UUID,
    user_id: Optional[UUID],
    action: str,
    entity_id: UUID,
    ip_address: Optional[str] = None
) -> AuditLog:
    audit = AuditLog(
        tenant_id=tenant_id,
        user_id=user_id,
        module_name="documents",
        action=action,
        entity_name="document",
        entity_id=entity_id,
        ip_address=ip_address
    )
    db.add(audit)
    db.commit()
    db.refresh(audit)
    return audit

def get_document_custody_trail(db: Session, tenant_id: UUID, document_id: UUID) -> List[AuditLog]:
    return db.query(AuditLog).filter(
        AuditLog.tenant_id == tenant_id,
        AuditLog.module_name == "documents",
        AuditLog.entity_name == "document",
        AuditLog.entity_id == document_id
    ).order_by(AuditLog.created_at.asc()).all()
