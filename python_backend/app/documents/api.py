import os
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, UploadFile, File, Form, Query, Request, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.api.dependencies import get_db, get_current_user
from app.documents import service as doc_service
from app.documents.schemas import (
    DocumentResponse,
    IntakeChannel,
    QuarantineStatus,
    ProcessingStatus
)
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()

@router.post("/intake", response_model=StandardResponse)
async def document_intake(
    file: UploadFile = File(...),
    intake_channel: IntakeChannel = Form(IntakeChannel.PORTAL_UPLOAD),
    shipment_id: Optional[UUID] = Form(None),
    document_type_id: Optional[str] = Form(None),
    request: Request = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    ip_address = request.client.host if request and request.client else None
    document = doc_service.process_document_intake(
        db=db,
        file=file,
        intake_channel=intake_channel.value,
        current_user=current_user,
        shipment_id=shipment_id,
        document_type_id=document_type_id,
        ip_address=ip_address
    )
    return StandardResponse(
        success=True,
        message="Document uploaded and processed successfully",
        data=DocumentResponse.model_validate(document).model_dump()
    )

@router.get("", response_model=StandardResponse)
def list_documents(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    document_type_id: Optional[str] = Query(None),
    processing_status: Optional[ProcessingStatus] = Query(None),
    quarantine_status: Optional[QuarantineStatus] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    documents = doc_service.list_tenant_documents(
        db=db,
        tenant_id=current_user.tenant_id,
        skip=skip,
        limit=limit,
        document_type_id=document_type_id,
        processing_status=processing_status.value if processing_status else None,
        quarantine_status=quarantine_status.value if quarantine_status else None
    )
    return StandardResponse(
        success=True,
        message="Documents retrieved successfully",
        data=[DocumentResponse.model_validate(d).model_dump() for d in documents]
    )

@router.get("/{document_id}", response_model=StandardResponse)
def get_document(
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = doc_service.get_document(db, document_id, current_user.tenant_id)
    return StandardResponse(
        success=True,
        message="Document details fetched successfully",
        data=DocumentResponse.model_validate(document).model_dump()
    )

@router.get("/{document_id}/download")
def download_document_file(
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = doc_service.get_document(db, document_id, current_user.tenant_id)
    if not document.file_path or not os.path.exists(document.file_path):
        raise HTTPException(status_code=404, detail="Physical document file not found on disk")
    return FileResponse(
        path=document.file_path,
        media_type=document.mime_type or "application/pdf",
        headers={"Content-Disposition": f'inline; filename="{document.file_name}"'}
    )

@router.get("/{document_id}/custody", response_model=StandardResponse)
def get_document_chain_of_custody(
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    audit_logs = doc_service.get_document_custody(db, document_id, current_user.tenant_id)
    custody_trail = [
        {
            "audit_id": str(a.audit_id),
            "action": a.action,
            "user_id": str(a.user_id) if a.user_id else None,
            "ip_address": a.ip_address,
            "timestamp": a.created_at.isoformat() if a.created_at else None
        }
        for a in audit_logs
    ]
    return StandardResponse(
        success=True,
        message="Chain of custody audit trail retrieved successfully",
        data=custody_trail
    )
