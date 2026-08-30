from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime
from uuid import UUID


class RunCreate(BaseModel):
    source_file_name: Optional[str] = None
    total_items: int = 0


class RowResultCreate(BaseModel):
    raw_description: str
    outcome: str  # CLASSIFIED, NEEDS_REVIEW, UNCLASSIFIABLE
    item_id: Optional[UUID] = None
    confidence_score: Optional[float] = None
    notes: Optional[str] = None


class RunResponse(BaseModel):
    run_id: UUID
    tenant_id: UUID
    organization_id: UUID
    source_file_name: Optional[str] = None
    total_items: int
    classified_count: int
    needs_review_count: int
    unclassifiable_count: int
    row_results: list[dict[str, Any]]
    status: str
    triggered_by: Optional[UUID] = None
    started_at: datetime
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True
