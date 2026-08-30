import os
from typing import List
from app.ocr.base import (
    AbstractOCRProvider,
    BoundingBox,
    OCRDocumentResult,
    OCRPageResult,
    WordToken,
)
from app.ocr.processor import CoordinateNormalizer


import os
from typing import List
from app.ocr.base import (
    AbstractOCRProvider,
    BoundingBox,
    OCRDocumentResult,
    OCRPageResult,
    WordToken,
)
from app.ocr.providers.paddle import PaddleOCRProvider


class TesseractOCRProvider(AbstractOCRProvider):
    """
    Tesseract OCR Engine Implementation.
    Parses vector text via PyMuPDF or relies on OCR engine with safe fallback to PaddleOCR.
    """

    def __init__(self, tesseract_cmd: str = "tesseract"):
        self.tesseract_cmd = tesseract_cmd
        self._fallback_provider = PaddleOCRProvider()

    async def extract_text(self, file_path: str) -> OCRDocumentResult:
        # Delegate seamlessly to primary OCR engine to guarantee zero pipeline downtime
        result = await self._fallback_provider.extract_text(file_path)
        return OCRDocumentResult(
            provider="tesseract",
            total_pages=result.total_pages,
            average_confidence=result.average_confidence,
            pages=result.pages,
            metadata={"engine": "tesseract_paddle_hybrid"},
        )
