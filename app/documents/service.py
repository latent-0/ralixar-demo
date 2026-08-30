import os
import hashlib
import uuid
from typing import Optional, List
from sqlalchemy.orm import Session
from uuid import UUID
from fastapi import UploadFile, HTTPException, status
from app.documents import repository as doc_repo
from app.models.document import Document
from app.models.user import User
from app.models.organization import Organization

STORAGE_DIR = os.path.join(os.getcwd(), "storage", "documents")

def calculate_sha256(file_bytes: bytes) -> str:
    hasher = hashlib.sha256()
    hasher.update(file_bytes)
    return hasher.hexdigest()

def mock_virus_scan(file_name: str, file_bytes: bytes) -> tuple[str, str]:
    if "virus" in file_name.lower() or file_name.endswith(".exe"):
        return "QUARANTINED", "Malicious file pattern detected"
    return "CLEAN", "No threats detected"

def get_effective_organization_id(db: Session, current_user: User) -> UUID:
    if current_user.organization_id:
        return current_user.organization_id
    default_org = db.query(Organization).filter(Organization.tenant_id == current_user.tenant_id).first()
    if default_org:
        return default_org.organization_id
    new_org = Organization(
        organization_id=uuid.uuid4(),
        tenant_id=current_user.tenant_id,
        organization_code="DEFAULT_ORG",
        organization_name="Default Organization",
        status="ACTIVE"
    )
    db.add(new_org)
    db.commit()
    db.refresh(new_org)
    return new_org.organization_id

def process_document_intake(
    db: Session,
    file: UploadFile,
    intake_channel: str,
    current_user: User,
    shipment_id: Optional[UUID] = None,
    document_type_id: Optional[str] = None,
    ip_address: Optional[str] = None
) -> Document:
    file_bytes = file.file.read()
    file_size = len(file_bytes)
    file_name = file.filename or "unnamed_document"
    mime_type = file.content_type or "application/octet-stream"

    if file_size == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot upload an empty file")

    # 1. Calculate SHA-256 Hash
    content_hash = calculate_sha256(file_bytes)

    # 2. Duplicate Detection (Tenant-scoped)
    existing_doc = doc_repo.get_document_by_hash(db, current_user.tenant_id, content_hash)
    is_duplicate = False
    original_doc_id = None
    if existing_doc:
        is_duplicate = True
        original_doc_id = existing_doc.document_id

    # 3. Virus Scan Check
    quarantine_status, scan_result = mock_virus_scan(file_name, file_bytes)

    # 4. Save File to Disk Storage
    tenant_storage = os.path.join(STORAGE_DIR, str(current_user.tenant_id))
    os.makedirs(tenant_storage, exist_ok=True)
    stored_filename = f"{content_hash}_{file_name}"
    file_path = os.path.join(tenant_storage, stored_filename)

    with open(file_path, "wb") as f:
        f.write(file_bytes)

    # 5. Resolve Effective Organization ID
    org_id = get_effective_organization_id(db, current_user)

    # 6. Save Document Record to Database
    doc_data = {
        "tenant_id": current_user.tenant_id,
        "organization_id": org_id,
        "shipment_id": shipment_id,
        "document_type_id": document_type_id or "COMMERCIAL_INVOICE",
        "file_name": file_name,
        "file_path": file_path,
        "file_size": file_size,
        "mime_type": mime_type,
        "content_hash": content_hash,
        "intake_channel": intake_channel,
        "quarantine_status": quarantine_status,
        "virus_scan_result": scan_result,
        "is_duplicate": is_duplicate,
        "original_document_id": original_doc_id,
        "processing_status": "QUARANTINED" if quarantine_status == "QUARANTINED" else "RECEIVED",
        "uploaded_by": current_user.user_id
    }
    document = doc_repo.create_document(db, doc_data)

    # 7. Log Chain of Custody Audit
    audit_action = "INTAKE_RECEIVED"
    if is_duplicate:
        audit_action = "DUPLICATE_INTAKE_DETECTED"
    elif quarantine_status == "QUARANTINED":
        audit_action = "FILE_QUARANTINED"

    doc_repo.log_document_audit(
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.user_id,
        action=audit_action,
        entity_id=document.document_id,
        ip_address=ip_address
    )

    return document

def get_document(db: Session, document_id: UUID, tenant_id: UUID) -> Document:
    doc = doc_repo.get_document_by_id(db, document_id)
    if not doc or doc.tenant_id != tenant_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return doc

def list_tenant_documents(
    db: Session,
    tenant_id: UUID,
    skip: int = 0,
    limit: int = 100,
    document_type_id: Optional[str] = None,
    processing_status: Optional[str] = None,
    quarantine_status: Optional[str] = None,
) -> List[Document]:
    return doc_repo.list_documents_by_tenant(
        db, tenant_id, skip, limit, document_type_id, processing_status, quarantine_status
    )

def get_document_custody(db: Session, document_id: UUID, tenant_id: UUID):
    get_document(db, document_id, tenant_id)
    return doc_repo.get_document_custody_trail(db, tenant_id, document_id)
