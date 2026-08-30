import os
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.api.dependencies import get_db, get_current_user
from app.auth.schemas import StandardResponse
from app.generation.numbering import NumberingSeriesService
from app.generation.repository import GenerationRepository
from app.generation.schemas import (
    AnnexureGenerationRequest,
    COOGenerationRequest,
    DeliveryOrderGenerationRequest,
    InvoiceGenerationRequest,
    PackingListGenerationRequest,
)
from app.generation.service import GenerationService
from app.models.user import User

router = APIRouter(prefix="/documents", tags=["Trade Document Generation & PDF Engine (E2-S5)"])


@router.post("/generate/invoice", response_model=StandardResponse, status_code=status.HTTP_201_CREATED)
def generate_commercial_invoice(
    payload: InvoiceGenerationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate a formal, print-ready Commercial Invoice PDF and save to database."""
    res = GenerationService.generate_commercial_invoice(db, payload, current_user)
    return StandardResponse(
        success=True,
        message="Commercial Invoice PDF generated successfully",
        data=res.model_dump(),
    )


@router.post("/generate/packing-list", response_model=StandardResponse, status_code=status.HTTP_201_CREATED)
def generate_packing_list(
    payload: PackingListGenerationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate a formal, print-ready Export Packing List PDF with carton and weight breakdowns."""
    res = GenerationService.generate_packing_list(db, payload, current_user)
    return StandardResponse(
        success=True,
        message="Packing List PDF generated successfully",
        data=res.model_dump(),
    )


@router.post("/generate/coo", response_model=StandardResponse, status_code=status.HTTP_201_CREATED)
def generate_coo(
    payload: COOGenerationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate a formal Certificate of Origin (COO) PDF with Chamber of Commerce certification."""
    res = GenerationService.generate_coo(db, payload, current_user)
    return StandardResponse(
        success=True,
        message="Certificate of Origin PDF generated successfully",
        data=res.model_dump(),
    )


@router.post("/generate/delivery-order", response_model=StandardResponse, status_code=status.HTTP_201_CREATED)
def generate_delivery_order(
    payload: DeliveryOrderGenerationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate an Ocean Carrier Cargo Release Delivery Order PDF."""
    res = GenerationService.generate_delivery_order(db, payload, current_user)
    return StandardResponse(
        success=True,
        message="Delivery Order PDF generated successfully",
        data=res.model_dump(),
    )


@router.post("/generate/annexures", response_model=StandardResponse, status_code=status.HTTP_201_CREATED)
def generate_annexure(
    payload: AnnexureGenerationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate a Customs Statutory Declaration Annexure PDF."""
    res = GenerationService.generate_annexure(db, payload, current_user)
    return StandardResponse(
        success=True,
        message="Customs Annexure PDF generated successfully",
        data=res.model_dump(),
    )


@router.get("/generated/{document_id}/download")
def download_generated_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Download the raw generated PDF file directly."""
    doc = GenerationRepository.get_document_by_id(db, document_id, current_user.tenant_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if not os.path.exists(doc.file_path):
        raise HTTPException(status_code=404, detail="Physical PDF file not found on disk")

    return FileResponse(
        path=doc.file_path,
        filename=doc.file_name,
        media_type="application/pdf",
        content_disposition_type="attachment",
    )


@router.get("/numbering/gaps", response_model=StandardResponse)
def check_numbering_gaps(
    prefix: str = Query("INV", description="Series prefix e.g. INV, PL, COO, DO"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Detect missing sequential numbers in a series for compliance auditing."""
    gaps = NumberingSeriesService.detect_numbering_gaps(db, current_user.tenant_id, prefix)
    return StandardResponse(
        success=True,
        message=f"Detected {len(gaps)} gaps in {prefix} series",
        data={"prefix": prefix, "missing_sequences": gaps},
    )
