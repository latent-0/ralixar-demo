from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from typing import Optional
from app.api.dependencies import get_db, get_current_user
from app.ReferenceDataSource import service
from app.ReferenceDataSource.schemas import SourceCreate, SourceUpdate, SyncRunCreate, SourceResponse
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()


@router.post("", response_model=StandardResponse)
def create_source(body: SourceCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.create(db, body)
    return StandardResponse(success=True, message="Reference data source created", data=SourceResponse.model_validate(obj).model_dump())


@router.get("", response_model=StandardResponse)
def list_sources(source_category: Optional[str] = None, skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    objs = service.list_all(db, source_category, skip, limit)
    return StandardResponse(success=True, message="Sources fetched successfully", data=[SourceResponse.model_validate(o).model_dump() for o in objs])


@router.get("/health", response_model=StandardResponse)
def health_board(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    objs = service.list_health(db)
    return StandardResponse(success=True, message="Source health fetched successfully", data=[SourceResponse.model_validate(o).model_dump() for o in objs])


@router.get("/{source_id}", response_model=StandardResponse)
def get_source(source_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.get(db, source_id)
    return StandardResponse(success=True, message="Source fetched successfully", data=SourceResponse.model_validate(obj).model_dump())


@router.put("/{source_id}", response_model=StandardResponse)
def update_source(source_id: UUID, body: SourceUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.update(db, source_id, body)
    return StandardResponse(success=True, message="Source updated successfully", data=SourceResponse.model_validate(obj).model_dump())


@router.post("/{source_id}/sync-runs", response_model=StandardResponse)
def record_sync(source_id: UUID, body: SyncRunCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.record_sync(db, source_id, body, user_id=current_user.user_id)
    return StandardResponse(success=True, message="Sync run recorded - telemetry appended and health updated", data=SourceResponse.model_validate(obj).model_dump())
