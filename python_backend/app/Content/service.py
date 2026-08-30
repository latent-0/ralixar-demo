import uuid as uuid_lib
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.Content import repository as repo
from app.Content.schemas import (
    ContentSetCreate, ContentSetUpdate, VersionCreate, VersionUpdate,
    ContentItemCreate, TelemetryCreate, UsageCreate,
)
from app.models.content_set import ContentSet
from app.models.content_version import ContentVersion
from app.models.content_item import ContentItem
from app.models.content_version_usage import ContentVersionUsage

_VALID_OWNERSHIP = {"OWNED", "LICENSED"}


def create_set(db: Session, set_in: ContentSetCreate) -> ContentSet:
    if set_in.ownership_type not in _VALID_OWNERSHIP:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"ownership_type must be one of {sorted(_VALID_OWNERSHIP)}.")
    if repo.get_set_by_code(db, set_in.content_set_code):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Content set code already exists.")
    data = set_in.model_dump()
    data["status"] = "ACTIVE"
    return repo.create_set(db, data)


def get_set(db: Session, content_set_id: UUID) -> ContentSet:
    obj = repo.get_set(db, content_set_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Content set not found")
    return obj


def list_sets(db: Session, skip: int = 0, limit: int = 100) -> list[ContentSet]:
    return repo.list_sets(db, skip, limit)


def update_set(db: Session, content_set_id: UUID, set_in: ContentSetUpdate) -> ContentSet:
    obj = get_set(db, content_set_id)
    return repo.update_set(db, obj, set_in.model_dump(exclude_unset=True))


def create_version(db: Session, content_set_id: UUID, v_in: VersionCreate) -> ContentVersion:
    get_set(db, content_set_id)
    data = v_in.model_dump()
    data.update({"content_set_id": content_set_id, "status": "DRAFT",
                 "diff_log": [], "refresh_telemetry": []})
    return repo.create_version(db, data)


def get_version(db: Session, content_version_id: UUID) -> ContentVersion:
    obj = repo.get_version(db, content_version_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Content version not found")
    return obj


def list_versions(db: Session, content_set_id: UUID) -> list[ContentVersion]:
    get_set(db, content_set_id)
    return repo.list_versions(db, content_set_id)


def resolve_version(db: Session, content_set_id: UUID, as_of) -> ContentVersion:
    get_set(db, content_set_id)
    obj = repo.get_published_version_for_date(db, content_set_id, as_of)
    if not obj:
        raise HTTPException(status_code=404, detail=f"No published version of this content set is in force on {as_of}.")
    return obj


def update_version(db: Session, content_version_id: UUID, v_in: VersionUpdate) -> ContentVersion:
    obj = get_version(db, content_version_id)
    if obj.status != "DRAFT":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only DRAFT versions can be edited - published versions are immutable.")
    return repo.update_version(db, obj, v_in.model_dump(exclude_unset=True))


def add_item(db: Session, content_version_id: UUID, item_in: ContentItemCreate) -> ContentItem:
    version = get_version(db, content_version_id)
    if version.status != "DRAFT":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Items can only be added to DRAFT versions.")
    if repo.get_item_by_key(db, content_version_id, item_in.item_key):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="An item with this key already exists in this version.")
    data = item_in.model_dump()
    data["content_version_id"] = content_version_id
    return repo.create_item(db, data)


def list_items(db: Session, content_version_id: UUID, skip: int = 0, limit: int = 500) -> list[ContentItem]:
    get_version(db, content_version_id)
    return repo.list_items(db, content_version_id, skip, limit)


def publish_version(db: Session, content_version_id: UUID, user_id: UUID) -> ContentVersion:
    version = get_version(db, content_version_id)
    if version.status != "DRAFT":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Version is {version.status}; only DRAFT can be published.")

    previous = repo.get_current_published(db, version.content_set_id)

    diff_log: list[dict] = []
    if previous is not None:
        if version.effective_from <= previous.effective_from:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New version's effective_from must be after the currently published version's effective_from.")
        old_items = {i.item_key: i.payload for i in repo.list_items(db, previous.content_version_id, 0, 100000)}
        new_items = {i.item_key: i.payload for i in repo.list_items(db, version.content_version_id, 0, 100000)}
        prev_id = str(previous.content_version_id)
        for key in new_items.keys() - old_items.keys():
            diff_log.append({"item_key": key, "change_type": "ADDED", "old_payload": None, "new_payload": new_items[key], "previous_version_id": prev_id})
        for key in old_items.keys() - new_items.keys():
            diff_log.append({"item_key": key, "change_type": "REMOVED", "old_payload": old_items[key], "new_payload": None, "previous_version_id": prev_id})
        for key in new_items.keys() & old_items.keys():
            if new_items[key] != old_items[key]:
                diff_log.append({"item_key": key, "change_type": "MODIFIED", "old_payload": old_items[key], "new_payload": new_items[key], "previous_version_id": prev_id})
        repo.update_version(db, previous, {"status": "SUPERSEDED", "effective_to": version.effective_from - timedelta(days=1)})

    return repo.update_version(
        db, version,
        {"status": "PUBLISHED", "published_by": user_id,
         "published_at": datetime.now(timezone.utc), "diff_log": diff_log},
        jsonb_fields={"diff_log"},
    )


def add_telemetry(db: Session, content_version_id: UUID, t_in: TelemetryCreate) -> ContentVersion:
    version = get_version(db, content_version_id)
    telemetry = list(version.refresh_telemetry or [])
    entry = t_in.model_dump()
    for f in ("started_at", "completed_at", "sla_deadline"):
        if entry.get(f) is not None:
            entry[f] = entry[f].isoformat()
    entry["run_id"] = str(uuid_lib.uuid4())
    telemetry.append(entry)
    return repo.update_version(db, version, {"refresh_telemetry": telemetry}, jsonb_fields={"refresh_telemetry"})


def record_usage(db: Session, content_version_id: UUID, u_in: UsageCreate) -> ContentVersionUsage:
    version = get_version(db, content_version_id)
    if version.status == "DRAFT":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Usage cannot be recorded against a DRAFT version.")
    data = u_in.model_dump()
    data["content_version_id"] = content_version_id
    return repo.create_usage(db, data)
