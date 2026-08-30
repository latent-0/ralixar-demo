import re
from typing import Any, Dict, List, Optional, Tuple
from pydantic import BaseModel, Field
from app.extraction.engine.parsing_utils import parse_locale_amount, find_phrase_bbox


class ExtractedField(BaseModel):
    field_name: str
    field_category: str = "HEADER"
    extracted_value: Optional[str] = None
    confidence_score: float = Field(0.0, ge=0.0, le=1.0)
    bounding_box: Optional[Dict[str, Any]] = None


class HeaderExtractor:
    """
    Enterprise Spatial and Key-Value Header Extractor.
    Fixed:
      - Dynamic specificity confidence scoring
      - Anchored Invoice# regex
      - Duplicate key preservation
      - Exact multi-word bounding box calculation
      - Entity race condition resolution
    """

    LEGAL_ENTITY_PATTERN = re.compile(
        r"\b[A-Za-z0-9\s,\.\-&]+?\b(?:Pvt\.?\s*Ltd\.?|Ltd\.?|Inc\.?|LLC|GmbH|AG|Corp\.?|Corporation|S\.A\.|Co\.?)\b",
        re.IGNORECASE,
    )

    KEY_SPECIFICITY_WEIGHTS = {
        "invoice_number": [("invoice number", 0.99), ("invoice no", 0.98), ("inv no", 0.95), ("bill no", 0.90), ("ref no", 0.85)],
        "invoice_date": [("invoice date", 0.99), ("date of invoice", 0.98), ("doc date", 0.90), ("date", 0.85)],
        "currency": [("invoice currency", 0.99), ("document currency", 0.98), ("currency", 0.95), ("curr", 0.85)],
        "total_amount": [("grand total", 0.99), ("total invoice amount", 0.98), ("total amount", 0.95), ("total usd", 0.92), ("total inr", 0.92), ("total", 0.85)],
        "shipper_name": [("exporter (shipper)", 0.99), ("exporter name", 0.98), ("shipper name", 0.98), ("exporter", 0.95), ("shipper", 0.95), ("seller", 0.90), ("vendedor", 0.90)],
        "consignee_name": [("consignee (importer)", 0.99), ("consignee name", 0.98), ("importer name", 0.98), ("consignee", 0.95), ("importer", 0.95), ("buyer", 0.90), ("comprador", 0.90)],
        "port_of_loading": [("port of loading", 0.99), ("loading port", 0.95), ("pol", 0.92), ("origin port", 0.90)],
        "port_of_discharge": [("port of discharge", 0.99), ("discharge port", 0.95), ("pod", 0.92), ("destination port", 0.90)],
        "incoterms": [("incoterms", 0.99), ("delivery terms", 0.95), ("trade terms", 0.90)],
    }

    @classmethod
    def extract_header_fields(
        cls, raw_text: str, bounding_boxes: Optional[List[Dict[str, Any]]] = None
    ) -> List[ExtractedField]:
        fields: List[ExtractedField] = []
        text = raw_text or ""
        tokens = bounding_boxes or []
        lines = [l.strip() for l in text.splitlines() if l.strip()]

        kv_occurrences: List[Tuple[str, str, int]] = []

        for i, line in enumerate(lines):
            # Support multi key-value pairs on a single line (separated by multi-space or tab)
            chunks = [c.strip() for c in re.split(r"\s{2,}|\t", line) if c.strip()]
            for chunk in chunks:
                if ":" in chunk:
                    parts = chunk.split(":", 1)
                    k = parts[0].strip().lower()
                    v = parts[1].strip()
                    if k and v:
                        kv_occurrences.append((k, v, i))
                elif i + 1 < len(lines) and len(chunks) == 1:
                    k = chunk.strip().lower()
                    v = lines[i + 1].strip()
                    if len(k) < 35 and ":" not in v:
                        kv_occurrences.append((k, v, i))

        def find_best_kv_match(field_key: str) -> Tuple[Optional[str], float]:
            patterns = cls.KEY_SPECIFICITY_WEIGHTS.get(field_key, [])
            best_val = None
            best_conf = 0.0

            for target_k, spec_score in patterns:
                for k, v, line_idx in kv_occurrences:
                    if target_k in k:
                        if not any(x in v.lower() for x in ["address:", "port of discharge:", "incoterms:", "total:"]):
                            if spec_score > best_conf:
                                best_val = v
                                best_conf = spec_score
            return best_val, best_conf

        # 1. Invoice Number
        inv_no, inv_conf = find_best_kv_match("invoice_number")
        if inv_no and (re.match(r"^[A-Z]{4}\d{7}$", inv_no.strip()) or any(x in inv_no.lower() for x in ["invoice no", "date", "exporter", "total"])):
            inv_no = None
        inv_no, inv_conf = find_best_kv_match("invoice_number")
        if not inv_no:
            m = re.search(
                r"^\s*(?:Invoice\s*No\.?|Invoice\s*\#|Inv\s*No\.?|EXP\s*No\.?|BILL\s*No\.?)[\s\:\-]*([A-Za-z0-9\-\/]{3,30})",
                text,
                re.MULTILINE | re.IGNORECASE,
            )
            if m:
                inv_no = m.group(1).strip()
                inv_conf = 0.85
            else:
                m_strict = re.search(r"\b((?:EXP|INV|LRL|BILL)[\-\/][a-zA-Z0-9\-\/]{3,20})\b", text)
                if m_strict:
                    inv_no = m_strict.group(1).strip()
                    inv_conf = 0.75

        if inv_no:
            bbox = find_phrase_bbox(inv_no, tokens)
            fields.append(
                ExtractedField(
                    field_name="invoice_number",
                    field_category="HEADER",
                    extracted_value=inv_no,
                    confidence_score=inv_conf,
                    bounding_box=bbox,
                )
            )

        # 2. Invoice Date
        inv_date, date_conf = find_best_kv_match("invoice_date")
        if inv_date:
            m_sub = re.search(r"(\d{1,2}[-\/\\.][a-zA-Z0-9]{2,8}[-\/\\.]\d{2,4}|\d{4}[-\/\\.]\d{1,2}[-\/\\.]\d{1,2})", inv_date)
            if m_sub:
                inv_date = m_sub.group(1).strip()
        else:
            m = re.search(r"\b(\d{1,2}[-\/\\.][a-zA-Z0-9]{2,8}[-\/\\.]\d{2,4}|\d{4}[-\/\\.]\d{1,2}[-\/\\.]\d{1,2})\b", text)
            if m:
                inv_date = m.group(1).strip()
                date_conf = 0.75

        if inv_date:
            bbox = find_phrase_bbox(inv_date, tokens)
            fields.append(
                ExtractedField(
                    field_name="invoice_date",
                    field_category="HEADER",
                    extracted_value=inv_date,
                    confidence_score=date_conf,
                    bounding_box=bbox,
                )
            )

        # 3. Currency Code and Symbol Matcher
        currency, curr_conf = find_best_kv_match("currency")
        if currency:
            m_c = re.search(r"\b(USD|INR|EUR|GBP|AED|CAD|AUD|SGD|JPY|RS|RUPEES)\b", currency, re.IGNORECASE)
            if m_c:
                currency = m_c.group(1).upper()
            else:
                currency = None

        if not currency:
            m = re.search(r"\b(USD|INR|EUR|GBP|AED|CAD|AUD|SGD|JPY)\b", text, re.IGNORECASE)
            if m:
                currency = m.group(1).upper()
                curr_conf = 0.85
            elif "$" in text:
                currency = "USD"
                curr_conf = 0.80
            elif "Rs" in text or "Rupees" in text:
                currency = "INR"
                curr_conf = 0.80

        if currency:
            if currency in ["RS", "RUPEES"]:
                currency = "INR"
            bbox = find_phrase_bbox(currency, tokens)
            fields.append(
                ExtractedField(
                    field_name="currency",
                    field_category="FINANCIAL",
                    extracted_value=currency,
                    confidence_score=curr_conf,
                    bounding_box=bbox,
                )
            )

        # 4. Total Financial Amount
        total_str, tot_conf = find_best_kv_match("total_amount")
        total_amt_str = None
        if total_str:
            m = re.search(r"([\d\.,]{3,15})", total_str)
            if m:
                parsed_val = parse_locale_amount(m.group(1))
                if parsed_val is not None:
                    total_amt_str = f"{parsed_val:.2f}"

        if not total_amt_str:
            m = re.search(
                r"(?:GRAND\s*TOTAL|TOTAL\s*AMOUNT|TOTAL)[:\s]*(?:USD|INR|EUR|GBP|RS|\$)?\s*([\d\.,]{3,15})",
                text,
                re.IGNORECASE,
            )
            if m:
                parsed_val = parse_locale_amount(m.group(1))
                if parsed_val is not None:
                    total_amt_str = f"{parsed_val:.2f}"
                    tot_conf = 0.80

        if total_amt_str:
            bbox = find_phrase_bbox(total_amt_str, tokens)
            fields.append(
                ExtractedField(
                    field_name="total_amount",
                    field_category="FINANCIAL",
                    extracted_value=total_amt_str,
                    confidence_score=tot_conf,
                    bounding_box=bbox,
                )
            )

        # 5. Shipper / Exporter Legal Entity Name
        shipper, shipper_conf = find_best_kv_match("shipper_name")
        if not shipper:
            m_entity = cls.LEGAL_ENTITY_PATTERN.search(text)
            if m_entity:
                shipper = m_entity.group(0).strip()
                shipper_conf = 0.82

        if shipper:
            bbox = find_phrase_bbox(shipper, tokens)
            fields.append(
                ExtractedField(
                    field_name="shipper_name",
                    field_category="PARTY",
                    extracted_value=shipper,
                    confidence_score=shipper_conf,
                    bounding_box=bbox,
                )
            )

        # 6. Consignee / Importer Legal Entity Name
        consignee, consignee_conf = find_best_kv_match("consignee_name")
        if not consignee:
            entities = cls.LEGAL_ENTITY_PATTERN.findall(text)
            for ent in entities:
                ent_clean = ent.strip()
                if not shipper or ent_clean.lower() != shipper.lower():
                    consignee = ent_clean
                    consignee_conf = 0.80
                    break

        if consignee:
            bbox = find_phrase_bbox(consignee, tokens)
            fields.append(
                ExtractedField(
                    field_name="consignee_name",
                    field_category="PARTY",
                    extracted_value=consignee,
                    confidence_score=consignee_conf,
                    bounding_box=bbox,
                )
            )

        # 7. Port of Loading
        pol, pol_conf = find_best_kv_match("port_of_loading")
        if pol:
            pol = pol.split("Port of Discharge")[0].strip().rstrip("|").strip()
        else:
            m_pol = re.search(r"Port\s*of\s*Loading[:\s]*([^\n]+)", text, re.IGNORECASE)
            if m_pol:
                pol = m_pol.group(1).split("Port of Discharge")[0].strip()
                pol_conf = 0.85

        if pol:
            bbox = find_phrase_bbox(pol, tokens)
            fields.append(
                ExtractedField(
                    field_name="port_of_loading",
                    field_category="COMPLIANCE",
                    extracted_value=pol,
                    confidence_score=pol_conf,
                    bounding_box=bbox,
                )
            )

        # 8. Port of Discharge
        pod, pod_conf = find_best_kv_match("port_of_discharge")
        if not pod:
            m_pod = re.search(r"Port\s*of\s*Discharge[:\s]*([^\n]+)", text, re.IGNORECASE)
            if m_pod:
                pod = m_pod.group(1).strip()
                pod_conf = 0.85

        if pod:
            bbox = find_phrase_bbox(pod, tokens)
            fields.append(
                ExtractedField(
                    field_name="port_of_discharge",
                    field_category="COMPLIANCE",
                    extracted_value=pod,
                    confidence_score=pod_conf,
                    bounding_box=bbox,
                )
            )

        # 9. Incoterms
        incoterm, in_conf = find_best_kv_match("incoterms")
        if not incoterm:
            m_in = re.search(r"\b(FOB|CIF|CFR|EXW|DDP|DAP|FCA|CPT|CIP)\b[^\n]*", text, re.IGNORECASE)
            if m_in:
                incoterm = m_in.group(0).strip()
                in_conf = 0.85

        if incoterm:
            bbox = find_phrase_bbox(incoterm, tokens)
            fields.append(
                ExtractedField(
                    field_name="incoterms",
                    field_category="COMPLIANCE",
                    extracted_value=incoterm,
                    confidence_score=in_conf,
                    bounding_box=bbox,
                )
            )

        return fields

    extract_headers = extract_header_fields
