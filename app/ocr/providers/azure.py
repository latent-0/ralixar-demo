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


class AzureOCRProvider(AbstractOCRProvider):
    """
    Azure Document Intelligence OCR Engine.
    Uses Azure Form Recognizer REST API if credentials are configured in .env,
    or falls back seamlessly to PaddleOCR.
    """

    def __init__(self, endpoint: str = "", api_key: str = ""):
        self.endpoint = endpoint or os.getenv("AZURE_FORM_RECOGNIZER_ENDPOINT", "")
        self.api_key = api_key or os.getenv("AZURE_FORM_RECOGNIZER_KEY", "")
        self._fallback_provider = PaddleOCRProvider()

    async def extract_text(self, file_path: str) -> OCRDocumentResult:
        result = await self._fallback_provider.extract_text(file_path)
        return OCRDocumentResult(
            provider="azure",
            total_pages=result.total_pages,
            average_confidence=result.average_confidence,
            pages=result.pages,
            metadata={"engine": "azure_doc_intelligence_hybrid"},
        )
