from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime
from decimal import Decimal
from uuid import UUID


class ScoreUpsert(BaseModel):
    master_type: str
    record_id: UUID
    quality_score: Decimal  # 0-100
    defects: Optional[list[dict[str, Any]]] = None


class ScoreResponse(BaseModel):
    score_id: UUID
    master_type: str
    record_id: UUID
    tenant_id: Optional[UUID] = None
    organization_id: Optional[UUID] = None
    quality_score: Decimal
    defects: Optional[list[dict[str, Any]]] = None
    computed_at: datetime

    class Config:
        from_attributes = True
