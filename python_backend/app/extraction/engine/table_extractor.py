import re
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from app.extraction.engine.parsing_utils import (
    parse_locale_amount,
    find_phrase_bbox,
    validate_arithmetic_integrity,
)


class LineItemField(BaseModel):
    line_index: int
    product_code: Optional[str] = None
    hs_code: Optional[str] = None
    description: str
    quantity: float
    unit: str = "PCS"
    unit_price: float
    line_total: float
    confidence_score: float = Field(0.95, ge=0.0, le=1.0)
    bounding_box: Optional[Dict[str, Any]] = None


class TableExtractor:
    """
    Enterprise Universal Multi-Pattern Table & Line-Item Extractor.
    Designed for multinational trade compliance & customs document processing.
    Handles:
      - Dual Code Tables (Product Code + HSN Code)
      - Single HSN Code Tables
      - Single Product Code / SKU Tables
      - 4-Column Tables (Code + Desc + Qty + Amount)
      - Note-Based HSN Code Mapping
      - Optional Unit Column (PCS/KGS present or absent)
      - Layout & Column Order Neutrality
      - Arithmetic Cross-Validation
      - 2D Spatial Layout Line Reconstruction
    """

    @classmethod
    def _is_product_code(cls, tok: str) -> bool:
        tok_clean = tok.strip()
        if not tok_clean or tok_clean.isdigit() or "%" in tok_clean:
            return False
        if re.match(r"^(?:PRD|SKU|PART|ITEM|P/N|PN|ART|REF|CAT|CODE)[\-\_\:\.]?[A-Z0-9\-]+$", tok_clean, re.IGNORECASE):
            return True
        if re.search(r"\d", tok_clean) and len(tok_clean) >= 3 and not tok_clean.isalpha():
            return True
        return False

    @classmethod
    def _reconstruct_spatial_lines(cls, tokens: List[Dict[str, Any]]) -> List[str]:
        if not tokens:
            return []

        valid_tokens = [t for t in tokens if isinstance(t, dict) and "text" in t and "y" in t]
        if not valid_tokens:
            return []

        valid_tokens.sort(key=lambda t: (round(t.get("y", 0.0), 3), t.get("x", 0.0)))

        lines: List[List[Dict[str, Any]]] = []
        for t in valid_tokens:
            y = t.get("y", 0.0)
            if not lines:
                lines.append([t])
            else:
                last_line_y = lines[-1][0].get("y", 0.0)
                if abs(y - last_line_y) <= 0.012:
                    lines[-1].append(t)
                else:
                    lines.append([t])

        reconstructed: List[str] = []
        for line_tokens in lines:
            line_tokens.sort(key=lambda t: t.get("x", 0.0))
            line_str = " ".join([t.get("text", "").strip() for t in line_tokens if t.get("text")])
            if line_str.strip():
                reconstructed.append(line_str.strip())

        return reconstructed

    @classmethod
    def extract_line_items(
        cls, raw_text: str, bounding_boxes: Optional[List[Dict[str, Any]]] = None
    ) -> List[LineItemField]:
        text = raw_text or ""
        tokens = bounding_boxes or []

        # Extract HS codes from document notes if present (e.g. Note: HS Code reference 61091000 / 62034200)
        note_hs_codes: List[str] = []
        for line in text.splitlines():
            if "note" in line.lower() and "hs" in line.lower():
                matches = re.findall(r"\b(\d{6,10})\b", line)
                if matches:
                    note_hs_codes.extend(matches)

        raw_lines = [l.strip() for l in text.splitlines() if l.strip()]
        spatial_lines = cls._reconstruct_spatial_lines(tokens)
        lines = raw_lines + [sl for sl in spatial_lines if sl not in raw_lines]

        accumulated_items: List[LineItemField] = []
        seen_descriptions = set()

        def add_line_item(
            hs: Optional[str],
            desc: str,
            raw_qty: str,
            unit: Optional[str],
            raw_price: str,
            raw_total: str,
            prod_code: Optional[str] = None,
        ):
            nonlocal accumulated_items, seen_descriptions
            clean_desc = desc.strip()
            if not clean_desc or clean_desc.lower() in seen_descriptions:
                return

            clean_desc = re.sub(r"^\d+\s+", "", clean_desc).strip()

            qty = parse_locale_amount(raw_qty) or 1.0
            price = parse_locale_amount(raw_price) or 0.0
            line_total = parse_locale_amount(raw_total) or 0.0

            if price == 0.0 and line_total > 0 and qty > 0:
                price = round(line_total / qty, 2)

            # Assign note HS code if line item has no in-table HS code
            if not hs and len(accumulated_items) < len(note_hs_codes):
                hs = note_hs_codes[len(accumulated_items)]

            validated_total, math_conf, math_delta = validate_arithmetic_integrity(
                qty=qty, unit_price=price, line_total=line_total
            )

            bbox = find_phrase_bbox(clean_desc, tokens)
            seen_descriptions.add(clean_desc.lower())

            accumulated_items.append(
                LineItemField(
                    line_index=len(accumulated_items) + 1,
                    product_code=prod_code.strip() if prod_code else None,
                    hs_code=hs.strip() if hs else None,
                    description=clean_desc,
                    quantity=qty,
                    unit=unit.upper() if unit else "PCS",
                    unit_price=price,
                    line_total=validated_total,
                    confidence_score=math_conf,
                    bounding_box=bbox,
                )
            )

        # Regex 1: Dual Code (Prod Code + HSN + Desc + Qty + (optional Unit) + Price + Total)
        dual_code_regex = re.compile(
            r"^(?:\d+\s+)?([A-Za-z0-9\-\/]{3,20})\s+(\d{4,10})\s+([A-Za-z0-9\s,\.\-%\&'/\(\)\#]+?)\s+([\d\.,]+)\s+(?:([A-Za-z]{2,4})\s+)?([\d\.,]+)\s+([\d\.,]+)$",
            re.IGNORECASE,
        )

        # Regex 2: Single HSN Code (HSN + Desc + Qty + (optional Unit) + Price + Total)
        hsn_regex = re.compile(
            r"^(?:\d+\s+)?(\d{4,10})\s+([A-Za-z0-9\s,\.\-%\&'/\(\)\#]+?)\s+([\d\.,]+)\s+(?:([A-Za-z]{2,4})\s+)?([\d\.,]+)\s+([\d\.,]+)$",
            re.IGNORECASE,
        )

        # Regex 3: Single Product Code (Prod Code + Desc + Qty + (optional Unit) + Price + Total)
        prod_code_regex = re.compile(
            r"^(?:\d+\s+)?([A-Za-z0-9\-\/]{3,20})\s+([A-Za-z0-9\s,\.\-%\&'/\(\)\#]+?)\s+([\d\.,]+)\s+(?:([A-Za-z]{2,4})\s+)?([\d\.,]+)\s+([\d\.,]+)$",
            re.IGNORECASE,
        )

        # Regex 4: 4-Column Table Row (Code + Desc + Qty + Total Amount) -> User's 3rd Screenshot!
        four_col_regex = re.compile(
            r"^(?:\d+\s+)?([A-Za-z0-9\-\/]{3,20})\s+([A-Za-z0-9\s,\.\-%\&'/\(\)\#]+?)\s+([\d\.,]+)\s+([\d\.,]+)$",
            re.IGNORECASE,
        )

        for line in lines:
            norm_line = re.sub(r"\s*[\|	]\s*", "  ", line).strip()
            if not norm_line or any(k in norm_line.lower() for k in ["subtotal", "grand total", "total:", "freight:", "insurance:", "note:"]):
                continue

            m_dual = dual_code_regex.match(norm_line)
            if m_dual and cls._is_product_code(m_dual.group(1)):
                add_line_item(
                    prod_code=m_dual.group(1),
                    hs=m_dual.group(2),
                    desc=m_dual.group(3),
                    raw_qty=m_dual.group(4),
                    unit=m_dual.group(5),
                    raw_price=m_dual.group(6),
                    raw_total=m_dual.group(7),
                )
                continue

            m_hsn = hsn_regex.match(norm_line)
            if m_hsn:
                add_line_item(
                    hs=m_hsn.group(1),
                    desc=m_hsn.group(2),
                    raw_qty=m_hsn.group(3),
                    unit=m_hsn.group(4),
                    raw_price=m_hsn.group(5),
                    raw_total=m_hsn.group(6),
                )
                continue

            m_prod = prod_code_regex.match(norm_line)
            if m_prod and cls._is_product_code(m_prod.group(1)):
                add_line_item(
                    prod_code=m_prod.group(1),
                    hs=None,
                    desc=m_prod.group(2),
                    raw_qty=m_prod.group(3),
                    unit=m_prod.group(4),
                    raw_price=m_prod.group(5),
                    raw_total=m_prod.group(6),
                )
                continue

            # 4-Column Table Match (Product Code/HSN + Description + Qty + Total Amount)
            m_4col = four_col_regex.match(norm_line)
            if m_4col:
                c1 = m_4col.group(1).strip()
                hs_val = c1 if c1.isdigit() and len(c1) >= 4 else None
                prod_val = c1 if cls._is_product_code(c1) else None

                add_line_item(
                    prod_code=prod_val,
                    hs=hs_val,
                    desc=m_4col.group(2),
                    raw_qty=m_4col.group(3),
                    unit="PCS",
                    raw_price="0.0",
                    raw_total=m_4col.group(4),
                )
                continue

        # Re-index items cleanly
        for idx, item in enumerate(accumulated_items, 1):
            item.line_index = idx

        return accumulated_items

    extract_table = extract_line_items
