from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from typing import Optional
from app.api.dependencies import get_db, get_current_user
from app.QualityScore import service
from app.QualityScore.schemas import ScoreUpsert, ScoreResponse
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()


@router.put("", response_model=StandardResponse)
def upsert_score(body: ScoreUpsert, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.upsert(db, body, tenant_id=current_user.tenant_id, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Quality score upserted", data=ScoreResponse.model_validate(obj).model_dump())


@router.get("", response_model=StandardResponse)
def list_scores(master_type: Optional[str] = None, skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    objs = service.list_all(db, master_type, organization_id=current_user.organization_id, skip=skip, limit=limit)
    return StandardResponse(success=True, message="Quality scores fetched successfully", data=[ScoreResponse.model_validate(o).model_dump() for o in objs])


@router.get("/{master_type}/{record_id}", response_model=StandardResponse)
def get_score(master_type: str, record_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.get_by_record(db, master_type, record_id)
    return StandardResponse(success=True, message="Quality score fetched successfully", data=ScoreResponse.model_validate(obj).model_dump())
