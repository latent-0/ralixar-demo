from enum import Enum
from typing import Optional, Set


class Incoterm(str, Enum):
    EXW = "EXW"  # Ex Works
    FCA = "FCA"  # Free Carrier
    FAS = "FAS"  # Free Alongside Ship
    FOB = "FOB"  # Free On Board
    CFR = "CFR"  # Cost and Freight
    CIF = "CIF"  # Cost, Insurance and Freight
    CPT = "CPT"  # Carriage Paid To
    CIP = "CIP"  # Carriage and Insurance Paid To
    DAP = "DAP"  # Delivered at Place
    DPU = "DPU"  # Delivered at Place Unloaded
    DDP = "DDP"  # Delivered Duty Paid


VALID_INCOTERMS: Set[str] = {term.value for term in Incoterm}


def normalize_incoterm(text: Optional[str]) -> Optional[str]:
    if not text:
        return None
    cleaned = text.strip().upper()
    for term in VALID_INCOTERMS:
        if term in cleaned:
            return term
    return None
