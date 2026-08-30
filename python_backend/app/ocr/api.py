import uuid
from typing import List
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from app.api.dependencies import get_db, get_current_user
from app.auth.schemas import StandardResponse
from app.models.user import User
from app.ocr.schemas import DocumentPageResponse, OCRProcessResponse
from app.ocr.service import OCRService

router = APIRouter(prefix="/documents", tags=["OCR & Document Vision Engine (E2-S2)"])


@router.post("/{document_id}/ocr", response_model=StandardResponse, status_code=status.HTTP_200_OK)
def trigger_document_ocr(
    document_id: uuid.UUID,
    provider: str = Query(None, description="OCR Provider (mock, paddle, tesseract, azure)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Trigger Document OCR Pipeline with Pluggable Provider Selection."""
    result = OCRService.process_document_ocr(
        db=db,
        document_id=document_id,
        current_user=current_user,
        provider_name=provider,
    )
    return StandardResponse(
        success=True,
        message="Document OCR processed successfully",
        data={
            "document_id": result["document_id"],
            "provider": result["provider"],
            "total_pages": result["total_pages"],
            "status": result["status"],
            "pages": [DocumentPageResponse.model_validate(p).model_dump() for p in result["pages"]],
        },
    )


@router.get("/{document_id}/pages", response_model=StandardResponse)
def get_document_pages(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve all OCR pages with 2D bounding boxes and raw text."""
    pages = OCRService.get_document_pages(db=db, document_id=document_id, current_user=current_user)
    return StandardResponse(
        success=True,
        message="Document pages retrieved successfully",
        data=[DocumentPageResponse.model_validate(p).model_dump() for p in pages],
    )


@router.get("/{document_id}/pages/{page_number}", response_model=StandardResponse)
def get_document_page_by_number(
    document_id: uuid.UUID,
    page_number: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve specific OCR page details and coordinate map."""
    page = OCRService.get_page_by_number(
        db=db, document_id=document_id, page_number=page_number, current_user=current_user
    )
    return StandardResponse(
        success=True,
        message=f"Page {page_number} retrieved successfully",
        data=DocumentPageResponse.model_validate(page).model_dump(),
    )
