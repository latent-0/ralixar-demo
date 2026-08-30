import uuid
from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.api.dependencies import get_db, get_current_user
from app.auth.schemas import StandardResponse
from app.extraction.schemas import (
    DocumentExtractionResponse,
    ExtractionProcessResponse,
    ExtractionUpdateRequest,
)
from app.extraction.service import ExtractionService
from app.models.user import User

router = APIRouter(prefix="/documents", tags=["Document Intelligence & Structured Extraction (E2-S2)"])


@router.post("/{document_id}/extract", response_model=StandardResponse, status_code=status.HTTP_200_OK)
def trigger_document_extraction(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Execute Document Classification, Header Extraction, and Line Item Table Parsing."""
    result = ExtractionService.extract_document_data(
        db=db, document_id=document_id, current_user=current_user
    )
    return StandardResponse(
        success=True,
        message="Document intelligence extraction executed successfully",
        data=result,
    )


@router.get("/{document_id}/extractions", response_model=StandardResponse)
def get_document_extractions(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve all structured header and line-item extraction entities."""
    extractions = ExtractionService.get_extractions(
        db=db, document_id=document_id, current_user=current_user
    )
    return StandardResponse(
        success=True,
        message="Document extractions retrieved successfully",
        data=[DocumentExtractionResponse.model_validate(e).model_dump() for e in extractions],
    )


@router.put("/{document_id}/extractions/{extraction_id}", response_model=StandardResponse)
def update_document_extraction(
    document_id: uuid.UUID,
    extraction_id: uuid.UUID,
    payload: ExtractionUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Human-in-the-loop (HITL) manual review and value correction."""
    updated = ExtractionService.update_extraction(
        db=db,
        document_id=document_id,
        extraction_id=extraction_id,
        corrected_value=payload.corrected_value,
        current_user=current_user,
    )
    return StandardResponse(
        success=True,
        message="Extraction field verified and updated successfully",
        data=DocumentExtractionResponse.model_validate(updated).model_dump(),
    )


@router.post("/{document_id}/extractions/upsert", response_model=StandardResponse)
def upsert_document_extraction_endpoint(
    document_id: uuid.UUID,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upsert (create or update) structured extractions for human review."""
    ext_id = None
    if payload.get("extraction_id"):
        try:
            ext_id = uuid.UUID(payload.get("extraction_id"))
        except ValueError:
            ext_id = None

    updated = ExtractionService.upsert_extraction(
        db=db,
        document_id=document_id,
        extraction_id=ext_id,
        corrected_value=payload.get("corrected_value", ""),
        line_item_index=payload.get("line_item_index"),
        field_name=payload.get("field_name"),
        field_category=payload.get("field_category", "LINE_ITEM"),
        current_user=current_user,
    )
    return StandardResponse(
        success=True,
        message="Extraction upserted successfully",
        data=DocumentExtractionResponse.model_validate(updated).model_dump(),
    )
