from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from datetime import date
from app.api.dependencies import get_db, get_current_user
from app.Content import service
from app.Content.schemas import (
    ContentSetCreate, ContentSetUpdate, ContentSetResponse,
    VersionCreate, VersionUpdate, VersionResponse,
    ContentItemCreate, ContentItemResponse,
    TelemetryCreate, UsageCreate, UsageResponse,
)
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()

# ---- content sets ----

@router.post("/content-sets", response_model=StandardResponse)
def create_set(body: ContentSetCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.create_set(db, body)
    return StandardResponse(success=True, message="Content set created successfully", data=ContentSetResponse.model_validate(obj).model_dump())


@router.get("/content-sets", response_model=StandardResponse)
def list_sets(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    objs = service.list_sets(db, skip, limit)
    return StandardResponse(success=True, message="Content sets fetched successfully", data=[ContentSetResponse.model_validate(o).model_dump() for o in objs])


@router.get("/content-sets/{content_set_id}", response_model=StandardResponse)
def get_set(content_set_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.get_set(db, content_set_id)
    return StandardResponse(success=True, message="Content set fetched successfully", data=ContentSetResponse.model_validate(obj).model_dump())


@router.put("/content-sets/{content_set_id}", response_model=StandardResponse)
def update_set(content_set_id: UUID, body: ContentSetUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.update_set(db, content_set_id, body)
    return StandardResponse(success=True, message="Content set updated successfully", data=ContentSetResponse.model_validate(obj).model_dump())


# ---- versions (nested under set where set-scoped) ----

@router.post("/content-sets/{content_set_id}/versions", response_model=StandardResponse)
def create_version(content_set_id: UUID, body: VersionCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.create_version(db, content_set_id, body)
    return StandardResponse(success=True, message="Content version created (DRAFT)", data=VersionResponse.model_validate(obj).model_dump())


@router.get("/content-sets/{content_set_id}/versions", response_model=StandardResponse)
def list_versions(content_set_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    objs = service.list_versions(db, content_set_id)
    return StandardResponse(success=True, message="Versions fetched successfully", data=[VersionResponse.model_validate(o).model_dump() for o in objs])


@router.get("/content-sets/{content_set_id}/versions/resolve", response_model=StandardResponse)
def resolve_version(content_set_id: UUID, as_of: date, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.resolve_version(db, content_set_id, as_of)
    return StandardResponse(success=True, message="Version resolved successfully", data=VersionResponse.model_validate(obj).model_dump())


@router.get("/content-versions/{content_version_id}", response_model=StandardResponse)
def get_version(content_version_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.get_version(db, content_version_id)
    return StandardResponse(success=True, message="Version fetched successfully", data=VersionResponse.model_validate(obj).model_dump())


@router.put("/content-versions/{content_version_id}", response_model=StandardResponse)
def update_version(content_version_id: UUID, body: VersionUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.update_version(db, content_version_id, body)
    return StandardResponse(success=True, message="Version updated successfully", data=VersionResponse.model_validate(obj).model_dump())


@router.post("/content-versions/{content_version_id}/items", response_model=StandardResponse)
def add_item(content_version_id: UUID, body: ContentItemCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.add_item(db, content_version_id, body)
    return StandardResponse(success=True, message="Content item added successfully", data=ContentItemResponse.model_validate(obj).model_dump())


@router.get("/content-versions/{content_version_id}/items", response_model=StandardResponse)
def list_items(content_version_id: UUID, skip: int = 0, limit: int = 500, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    objs = service.list_items(db, content_version_id, skip, limit)
    return StandardResponse(success=True, message="Content items fetched successfully", data=[ContentItemResponse.model_validate(o).model_dump() for o in objs])


@router.post("/content-versions/{content_version_id}/publish", response_model=StandardResponse)
def publish_version(content_version_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.publish_version(db, content_version_id, user_id=current_user.user_id)
    return StandardResponse(success=True, message="Version published - diff written to diff_log, prior version superseded", data=VersionResponse.model_validate(obj).model_dump())


@router.post("/content-versions/{content_version_id}/telemetry", response_model=StandardResponse)
def add_telemetry(content_version_id: UUID, body: TelemetryCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.add_telemetry(db, content_version_id, body)
    return StandardResponse(success=True, message="Refresh telemetry recorded", data=VersionResponse.model_validate(obj).model_dump())


@router.post("/content-versions/{content_version_id}/usage", response_model=StandardResponse)
def record_usage(content_version_id: UUID, body: UsageCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = service.record_usage(db, content_version_id, body)
    return StandardResponse(success=True, message="Usage recorded successfully", data=UsageResponse.model_validate(obj).model_dump())
