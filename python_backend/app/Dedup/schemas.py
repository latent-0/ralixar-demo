from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime
from decimal import Decimal
from uuid import UUID


class CandidateCreate(BaseModel):
    master_type: str  # PARTY_MASTER, ITEM_MASTER, NODE_MASTER, ...
    record_a_id: UUID
    record_b_id: UUID
    match_score: Optional[Decimal] = None
    evidence: Optional[dict[str, Any]] = None


class MergeRequest(BaseModel):
    survivor_record_id: UUID
    survivorship_rules: Optional[dict[str, Any]] = None
    reversible_days: int = 30


class CandidateResponse(BaseModel):
    candidate_id: UUID
    master_type: str
    record_a_id: UUID
    record_b_id: UUID
    match_score: Optional[Decimal] = None
    evidence: Optional[dict[str, Any]] = None
    status: str
    reviewed_by: Optional[UUID] = None
    reviewed_at: Optional[datetime] = None
    merge_audit: Optional[dict[str, Any]] = None
    correction_labels: list[dict[str, Any]]
    created_at: datetime

    class Config:
        from_attributes = True
