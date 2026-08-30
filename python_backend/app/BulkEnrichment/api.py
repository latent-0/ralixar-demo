from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from app.api.dependencies import get_db, get_current_user
from app.BulkEnrichment import service
from app.BulkEnrichment.schemas import RunCreate, RowResultCreate, RunResponse
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()


@router.post("", response_model=StandardResponse)
def create_run(body: RunCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.create_run(db, body, tenant_id=current_user.tenant_id, organization_id=current_user.organization_id, user_id=current_user.user_id)
    return StandardResponse(success=True, message="Bulk enrichment run created", data=RunResponse.model_validate(obj).model_dump())


@router.get("", response_model=StandardResponse)
def list_runs(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    objs = service.list_runs(db, organization_id=current_user.organization_id, skip=skip, limit=limit)
    return StandardResponse(success=True, message="Runs fetched successfully", data=[RunResponse.model_validate(o).model_dump() for o in objs])


@router.get("/{run_id}", response_model=StandardResponse)
def get_run(run_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.get_run(db, run_id, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Run fetched successfully", data=RunResponse.model_validate(obj).model_dump())


@router.post("/{run_id}/rows", response_model=StandardResponse)
def add_row(run_id: UUID, body: RowResultCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.add_row_result(db, run_id, body, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Row result recorded", data=RunResponse.model_validate(obj).model_dump())


@router.post("/{run_id}/complete", response_model=StandardResponse)
def complete_run(run_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.complete_run(db, run_id, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Run completed", data=RunResponse.model_validate(obj).model_dump())
