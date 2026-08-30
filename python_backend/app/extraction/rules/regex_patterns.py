import re
from typing import Dict, Pattern

PATTERNS: Dict[str, Pattern] = {
    "invoice_number": re.compile(
        r"(?:invoice\s*(?:no|number|#)\s*[:\s#\-]*)([a-zA-Z0-9\-\/]{4,30})|\b(INV-[a-zA-Z0-9\-\/]{4,30})\b|\b([A-Z]{2,4}[0-9]{3,8})\b",
        re.IGNORECASE,
    ),
    "date": re.compile(
        r"(?:date[:\s]*)(\d{4}[-\/\.]\d{1,2}[-\/\.]\d{1,2}|\d{1,2}[-\/\.]\d{1,2}[-\/\.]\d{2,4})",
        re.IGNORECASE,
    ),
    "currency": re.compile(r"\b(USD|EUR|INR|GBP|AED|JPY|CAD|SGD|CNY|\$|€|£)\b", re.IGNORECASE),
    "amount": re.compile(
        r"(?:total\s*(?:amount|value|invoice\s*total)?[:\s]*(?:[A-Z]{3}|\$|€|£)?\s*)([\d,]+\.\d{2})",
        re.IGNORECASE,
    ),
    "total_amount": re.compile(
        r"(?:total\s*(?:amount|value|invoice\s*total)?[:\s]*(?:[A-Z]{3}|\$|€|£)?\s*)([\d,]+\.\d{2})",
        re.IGNORECASE,
    ),
    "hs_code": re.compile(r"\b(\d{4}(?:\.\d{2}(?:\.\d{2,4})?)?|\d{6,10})\b"),
    "container_number": re.compile(r"\b([A-Z]{4}\d{7})\b"),
    "iec_code": re.compile(r"(?:IEC[:\s]*)([A-Z0-9]{10})\b", re.IGNORECASE),
    "pol": re.compile(r"(?:POL|port\s*of\s*loading)[:\s]*([A-Za-z\s,\.]{3,30}?)(?=\s*(?:POD|port|total|amount|date|currency|\n|$))", re.IGNORECASE),
    "port_of_loading": re.compile(r"(?:POL|port\s*of\s*loading)[:\s]*([A-Za-z\s,\.]{3,30}?)(?=\s*(?:POD|port|total|amount|date|currency|\n|$))", re.IGNORECASE),
    "pod": re.compile(r"(?:POD|port\s*of\s*discharge)[:\s]*([A-Za-z\s,\.]{3,30}?)(?=\s*(?:POL|port|total|amount|date|currency|\n|$))", re.IGNORECASE),
    "port_of_discharge": re.compile(r"(?:POD|port\s*of\s*discharge)[:\s]*([A-Za-z\s,\.]{3,30}?)(?=\s*(?:POL|port|total|amount|date|currency|\n|$))", re.IGNORECASE),
    "shipper": re.compile(r"(?:shipper|exporter)[:\s]*([A-Za-z0-9\s,\.\-&]{3,60}?)(?=\s*(?:consignee|buyer|importer|POL|POD|\n|$))", re.IGNORECASE),
    "consignee": re.compile(r"(?:consignee|buyer|importer)[:\s]*([A-Za-z0-9\s,\.\-&]{3,60}?)(?=\s*(?:shipper|exporter|POL|POD|\n|$))", re.IGNORECASE),
}
