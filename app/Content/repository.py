from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified
from uuid import UUID
from datetime import date
from app.models.content_set import ContentSet
from app.models.content_version import ContentVersion
from app.models.content_item import ContentItem
from app.models.content_version_usage import ContentVersionUsage


def create_set(db: Session, data: dict) -> ContentSet:
    obj = ContentSet(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get_set(db: Session, content_set_id: UUID) -> ContentSet | None:
    return db.query(ContentSet).filter(ContentSet.content_set_id == content_set_id).first()


def get_set_by_code(db: Session, code: str) -> ContentSet | None:
    return db.query(ContentSet).filter(ContentSet.content_set_code == code).first()


def list_sets(db: Session, skip: int = 0, limit: int = 100) -> list[ContentSet]:
    return db.query(ContentSet).offset(skip).limit(limit).all()


def update_set(db: Session, obj: ContentSet, data: dict) -> ContentSet:
    for k, v in data.items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


def create_version(db: Session, data: dict) -> ContentVersion:
    obj = ContentVersion(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get_version(db: Session, content_version_id: UUID) -> ContentVersion | None:
    return db.query(ContentVersion).filter(ContentVersion.content_version_id == content_version_id).first()


def list_versions(db: Session, content_set_id: UUID) -> list[ContentVersion]:
    return (
        db.query(ContentVersion)
        .filter(ContentVersion.content_set_id == content_set_id)
        .order_by(ContentVersion.effective_from.desc())
        .all()
    )


def get_published_version_for_date(db: Session, content_set_id: UUID, as_of: date) -> ContentVersion | None:
    return (
        db.query(ContentVersion)
        .filter(
            ContentVersion.content_set_id == content_set_id,
            ContentVersion.status.in_(["PUBLISHED", "SUPERSEDED"]),
            ContentVersion.effective_from <= as_of,
            (ContentVersion.effective_to.is_(None)) | (ContentVersion.effective_to >= as_of),
        )
        .order_by(ContentVersion.effective_from.desc())
        .first()
    )


def get_current_published(db: Session, content_set_id: UUID) -> ContentVersion | None:
    return (
        db.query(ContentVersion)
        .filter(ContentVersion.content_set_id == content_set_id, ContentVersion.status == "PUBLISHED")
        .order_by(ContentVersion.effective_from.desc())
        .first()
    )


def update_version(db: Session, obj: ContentVersion, data: dict, jsonb_fields: set[str] | None = None) -> ContentVersion:
    for k, v in data.items():
        setattr(obj, k, v)
    for f in (jsonb_fields or set()):
        flag_modified(obj, f)
    db.commit()
    db.refresh(obj)
    return obj


def create_item(db: Session, data: dict) -> ContentItem:
    obj = ContentItem(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get_item_by_key(db: Session, content_version_id: UUID, item_key: str) -> ContentItem | None:
    return (
        db.query(ContentItem)
        .filter(ContentItem.content_version_id == content_version_id, ContentItem.item_key == item_key)
        .first()
    )


def list_items(db: Session, content_version_id: UUID, skip: int = 0, limit: int = 500) -> list[ContentItem]:
    return (
        db.query(ContentItem)
        .filter(ContentItem.content_version_id == content_version_id)
        .offset(skip).limit(limit).all()
    )


def create_usage(db: Session, data: dict) -> ContentVersionUsage:
    obj = ContentVersionUsage(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj
