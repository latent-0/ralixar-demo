from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from typing import Optional
from app.api.dependencies import get_db, get_current_user
from app.Dedup import service
from app.Dedup.schemas import CandidateCreate, MergeRequest, CandidateResponse
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()


@router.post("/candidates", response_model=StandardResponse)
def create_candidate(body: CandidateCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.create_candidate(db, body)
    return StandardResponse(success=True, message="Dedup candidate created", data=CandidateResponse.model_validate(obj).model_dump())


@router.get("/candidates", response_model=StandardResponse)
def list_candidates(master_type: Optional[str] = None, status: Optional[str] = None, skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    objs = service.list_all(db, master_type, status, skip, limit)
    return StandardResponse(success=True, message="Candidates fetched successfully", data=[CandidateResponse.model_validate(o).model_dump() for o in objs])


@router.get("/candidates/{candidate_id}", response_model=StandardResponse)
def get_candidate(candidate_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.get(db, candidate_id)
    return StandardResponse(success=True, message="Candidate fetched successfully", data=CandidateResponse.model_validate(obj).model_dump())


@router.post("/candidates/{candidate_id}/merge", response_model=StandardResponse)
def merge_candidate(candidate_id: UUID, body: MergeRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.merge(db, candidate_id, body, user_id=current_user.user_id)
    return StandardResponse(success=True, message="Merge recorded - audit written, reversible within window", data=CandidateResponse.model_validate(obj).model_dump())


@router.post("/candidates/{candidate_id}/reject", response_model=StandardResponse)
def reject_candidate(candidate_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.reject(db, candidate_id, user_id=current_user.user_id)
    return StandardResponse(success=True, message="Candidate rejected - NOT_A_DUPLICATE label recorded", data=CandidateResponse.model_validate(obj).model_dump())


@router.post("/candidates/{candidate_id}/reverse", response_model=StandardResponse)
def reverse_merge(candidate_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.reverse(db, candidate_id, user_id=current_user.user_id)
    return StandardResponse(success=True, message="Merge reversed (audit flags only - master data is not auto-restored)", data=CandidateResponse.model_validate(obj).model_dump())
