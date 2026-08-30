import re
from typing import Any, Dict, List, Optional, Tuple


def parse_locale_amount(raw_str: str) -> Optional[float]:
    """
    Parses financial numbers across US (1,234.56), EU (1.234,56), Indian (1,49,750.00), and integer formats.
    """
    if not raw_str:
        return None
    cleaned = raw_str.strip()

    # Handle US/UK/INR format: 1,234.56 or 1,49,750.00
    if "." in cleaned and "," in cleaned:
        if cleaned.rfind(".") > cleaned.rfind(","):
            cleaned = cleaned.replace(",", "")
        else:
            # EU format: 1.234,56 -> 1234.56
            cleaned = cleaned.replace(".", "").replace(",", ".")
    elif "," in cleaned and "." not in cleaned:
        parts = cleaned.split(",")
        if len(parts[-1]) == 2:
            cleaned = cleaned.replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")

    try:
        val = float(cleaned)
        return val if val >= 0 else None
    except ValueError:
        return None


def find_phrase_bbox(target_text: str, tokens: Optional[List[Dict[str, Any]]]) -> Optional[Dict[str, Any]]:
    """
    Locates 2D spatial bounding box for a target phrase within token list.
    Supports multi-word phrase bounding box aggregation.
    """
    if not target_text or not tokens:
        return None

    target_words = [w.lower().strip() for w in target_text.split() if w.strip()]
    if not target_words:
        return None

    matching_bboxes = []
    for tok in tokens:
        t_text = str(tok.get("text", "")).lower().strip()
        if t_text in target_words:
            matching_bboxes.append({
                "x": float(tok.get("x", 0.0)),
                "y": float(tok.get("y", 0.0)),
                "width": float(tok.get("width", 0.05)),
                "height": float(tok.get("height", 0.02)),
            })

    if not matching_bboxes:
        return None

    min_x = min(b["x"] for b in matching_bboxes)
    min_y = min(b["y"] for b in matching_bboxes)
    max_x = max(b["x"] + b["width"] for b in matching_bboxes)
    max_y = max(b["y"] + b["height"] for b in matching_bboxes)

    return {
        "x": round(min_x, 4),
        "y": round(min_y, 4),
        "width": round(max_x - min_x, 4),
        "height": round(max_y - min_y, 4),
    }


def validate_arithmetic_integrity(
    qty: float, unit_price: float, line_total: float
) -> Tuple[float, float, float]:
    """
    Validates qty * unit_price ≈ line_total.
    Returns: (validated_total, confidence_score, math_delta)
    """
    if qty <= 0 or unit_price <= 0:
        return line_total, 0.70, 999.0

    expected_total = round(qty * unit_price, 2)
    diff = abs(expected_total - line_total)

    if diff <= 0.05:
        # Arithmetic 100% verified
        return line_total, 0.99, diff
    elif line_total == 0 and expected_total > 0:
        # Auto-correct missing total from qty * price
        return expected_total, 0.92, 0.0
    else:
        # Arithmetic mismatch (OCR column noise) -> Low Confidence
        return line_total, 0.50, diff
