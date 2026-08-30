from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class BoundingBox(BaseModel):
    x: float = Field(..., description="Top-left X coordinate normalized (0-1)")
    y: float = Field(..., description="Top-left Y coordinate normalized (0-1)")
    width: float = Field(..., description="Box width normalized (0-1)")
    height: float = Field(..., description="Box height normalized (0-1)")


class WordToken(BaseModel):
    text: str
    confidence: float
    bounding_box: BoundingBox


class OCRPageResult(BaseModel):
    page_number: int
    raw_text: str
    confidence_score: float
    tokens: List[WordToken] = []
    bounding_boxes: Dict[str, Any] = {}
    metadata: Dict[str, Any] = {}


class OCRDocumentResult(BaseModel):
    provider: str
    total_pages: int
    average_confidence: float
    pages: List[OCRPageResult]
    metadata: Dict[str, Any] = {}


class AbstractOCRProvider(ABC):
    @abstractmethod
    async def extract_text(self, file_path: str) -> OCRDocumentResult:
        """Extract text, tokens, and bounding boxes from a document file path."""
        pass
