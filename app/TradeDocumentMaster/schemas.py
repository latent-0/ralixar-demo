from pydantic import BaseModel, constr
from typing import Optional
from datetime import datetime
from uuid import UUID


class TradeDocumentBase(BaseModel):
    document_code: constr(min_length=1, max_length=50)  # type: ignore
    document_name: constr(min_length=1, max_length=255)  # type: ignore
    document_category: Optional[str] = None
    country_id: Optional[UUID] = None
    version: Optional[str] = None


class TradeDocumentCreate(TradeDocumentBase):
    pass


class TradeDocumentUpdate(BaseModel):
    document_name: Optional[str] = None
    document_category: Optional[str] = None
    country_id: Optional[UUID] = None
    version: Optional[str] = None
    status: Optional[str] = None


class TradeDocumentResponse(TradeDocumentBase):
    document_type_id: UUID
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True