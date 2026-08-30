import uuid
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field, UUID4


class BoundingBoxSchema(BaseModel):
    x: float = Field(..., description="Normalized X coordinate (0.0 - 1.0)")
    y: float = Field(..., description="Normalized Y coordinate (0.0 - 1.0)")
    width: float = Field(..., description="Normalized width (0.0 - 1.0)")
    height: float = Field(..., description="Normalized height (0.0 - 1.0)")


class WordTokenSchema(BaseModel):
    text: str
    confidence: float
    bounding_box: BoundingBoxSchema


class DocumentPageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    page_id: UUID4
    document_id: UUID4
    page_number: int
    image_path: str
    ocr_status: str
    ocr_raw_text: Optional[str] = None
    bounding_box_data: Optional[Dict[str, Any]] = None


class OCRProcessResponse(BaseModel):
    document_id: str
    provider: str
    total_pages: int
    status: str
    pages: List[DocumentPageResponse]
