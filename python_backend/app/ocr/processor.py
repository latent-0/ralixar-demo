from typing import Any, Dict, List
from app.ocr.base import BoundingBox, OCRPageResult, WordToken


class CoordinateNormalizer:
    @staticmethod
    def normalize_box(
        x: float, y: float, width: float, height: float, image_width: float, image_height: float
    ) -> BoundingBox:
        norm_x = round(max(0.0, min(1.0, x / image_width if image_width > 0 else 0)), 4)
        norm_y = round(max(0.0, min(1.0, y / image_height if image_height > 0 else 0)), 4)
        norm_w = round(max(0.0, min(1.0, width / image_width if image_width > 0 else 0)), 4)
        norm_h = round(max(0.0, min(1.0, height / image_height if image_height > 0 else 0)), 4)
        return BoundingBox(x=norm_x, y=norm_y, width=norm_w, height=norm_h)

    @staticmethod
    def build_page_bounding_box_map(tokens: List[WordToken]) -> Dict[str, Any]:
        result: Dict[str, Any] = {}
        for idx, token in enumerate(tokens):
            key = f"token_{idx}_{token.text.lower()}"
            result[key] = {
                "text": token.text,
                "confidence": token.confidence,
                "box": token.bounding_box.model_dump(),
            }
        return result
