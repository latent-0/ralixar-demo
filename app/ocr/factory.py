import os
from app.ocr.base import AbstractOCRProvider
from app.ocr.providers.azure import AzureOCRProvider
from app.ocr.providers.paddle import PaddleOCRProvider
from app.ocr.providers.tesseract import TesseractOCRProvider


class OCRProviderFactory:
    @staticmethod
    def get_provider(provider_name: str = None) -> AbstractOCRProvider:
        # If not specified, read from .env DEFAULT_OCR_PROVIDER or fallback gracefully
        env_default = os.getenv("DEFAULT_OCR_PROVIDER", "paddle")
        name = (provider_name or env_default).lower()

        if name == "tesseract":
            return TesseractOCRProvider()
        elif name in ("paddle", "mock", "simulator", "default"):
            return PaddleOCRProvider()
        elif name in ("azure", "azure_doc_intelligence"):
            return AzureOCRProvider()
        else:
            # Safe fallback to PaddleOCRProvider so the server NEVER crashes
            return PaddleOCRProvider()
