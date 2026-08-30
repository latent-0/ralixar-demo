from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field, UUID4


class ExtractionUpdateRequest(BaseModel):
    corrected_value: str = Field(..., description="Corrected human verified ground truth value")
    notes: Optional[str] = None


class DocumentExtractionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    extraction_id: UUID4
    document_id: UUID4
    page_id: Optional[UUID4] = None
    field_category: str
    line_item_index: Optional[int] = None
    extracted_field: str
    extracted_value: Optional[str] = None
    corrected_value: Optional[str] = None
    confidence_score: Optional[float] = None
    bounding_box: Optional[Dict[str, Any]] = None
    extracted_by: Optional[str] = None
    verified_status: str
    created_at: datetime
    updated_at: datetime


class ExtractionProcessResponse(BaseModel):
    document_id: str
    document_type: Dict[str, Any]
    header_fields_extracted: int
    line_items_extracted: int
    status: str
    extracted_data: Optional[Dict[str, Any]] = None
