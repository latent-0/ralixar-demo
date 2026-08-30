from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime
from uuid import UUID


class UqcCreate(BaseModel):
    uqc_code: str
    uqc_name: str
    country_pack_code: str = "IN"


class UqcUpdate(BaseModel):
    uqc_name: Optional[str] = None
    status: Optional[str] = None


class MappingCreate(BaseModel):
    source_unit_code: str
    is_global: bool = False  # true = null organization_id (global default)


class UqcResponse(BaseModel):
    uqc_id: UUID
    uqc_code: str
    uqc_name: str
    country_pack_code: str
    unit_mappings: list[dict[str, Any]]
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
