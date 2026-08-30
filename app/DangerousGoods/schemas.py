from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime
from uuid import UUID


class DgCreate(BaseModel):
    un_number: str
    proper_shipping_name: str
    imdg_class: Optional[str] = None
    iata_class: Optional[str] = None
    packing_group: Optional[str] = None
    msds_reference: Optional[str] = None
    segregation_flags: Optional[dict[str, Any]] = None
    country_pack_code: str = "IN"


class DgUpdate(BaseModel):
    proper_shipping_name: Optional[str] = None
    imdg_class: Optional[str] = None
    iata_class: Optional[str] = None
    packing_group: Optional[str] = None
    msds_reference: Optional[str] = None
    segregation_flags: Optional[dict[str, Any]] = None
    status: Optional[str] = None


class DgResponse(DgCreate):
    dg_id: UUID
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
