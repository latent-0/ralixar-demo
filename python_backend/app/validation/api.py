import uuid
from datetime import datetime
from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.api.dependencies import get_db, get_current_user
from app.auth.schemas import StandardResponse
from app.models.user import User
from app.validation.schemas import (
    DocumentValidationItemResponse,
    ValidationScorecardResponse,
)
from app.validation.service import ValidationService

router = APIRouter(prefix="/documents", tags=["Compliance & Validation Rules Engine (E2-S4)"])


@router.post("/{document_id}/validate", response_model=StandardResponse, status_code=status.HTTP_200_OK)
def trigger_document_validation(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Execute EXIM Validation Rules: Financial Math Check, Cross-Document Consistency, and Customs Compliance."""
    scorecard = ValidationService.validate_document(
        db=db, document_id=document_id, current_user=current_user
    )
    return StandardResponse(
        success=True,
        message="Document validation and compliance scorecard generated successfully",
        data=scorecard.model_dump(),
    )


@router.get("/{document_id}/validations", response_model=StandardResponse)
def get_document_validations(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve all validation records and discrepancy audit logs for a document."""
    validations = ValidationService.get_document_validations(
        db=db, document_id=document_id, current_user=current_user
    )
    
    formatted_data = []
    for v in validations:
        item_dict = {
            "validation_id": str(v.validation_id),
            "document_id": str(v.document_id),
            "validation_rule": v.validation_rule,
            "severity": v.severity,
            "validation_result": v.validation_result,
            "remarks": v.remarks,
            "validated_at": v.validated_at if getattr(v, "validated_at", None) else datetime.utcnow(),
            "created_at": getattr(v, "validated_at", None) or getattr(v, "created_at", None) or datetime.utcnow(),
        }
        formatted_data.append(item_dict)

    return StandardResponse(
        success=True,
        message="Document validations retrieved successfully",
        data=formatted_data,
    )
