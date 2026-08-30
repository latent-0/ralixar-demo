from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified
from uuid import UUID
from app.models.item_master import ItemMaster
from app.models.item_hs_code_history import ItemHsCodeHistory


def create_item(db: Session, data: dict) -> ItemMaster:
    obj = ItemMaster(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get_item(db: Session, item_id: UUID) -> ItemMaster | None:
    return db.query(ItemMaster).filter(ItemMaster.item_id == item_id).first()


def get_item_by_code(db: Session, tenant_id: UUID, item_code: str) -> ItemMaster | None:
    return db.query(ItemMaster).filter(ItemMaster.tenant_id == tenant_id, ItemMaster.item_code == item_code).first()


def get_items(db: Session, organization_id: UUID, skip: int = 0, limit: int = 100) -> list[ItemMaster]:
    return db.query(ItemMaster).filter(ItemMaster.organization_id == organization_id).offset(skip).limit(limit).all()


def update_item(db: Session, obj: ItemMaster, data: dict, jsonb_fields: set[str] | None = None) -> ItemMaster:
    for k, v in data.items():
        setattr(obj, k, v)
    for f in (jsonb_fields or set()):
        flag_modified(obj, f)
    db.commit()
    db.refresh(obj)
    return obj


def create_hs_code(db: Session, data: dict) -> ItemHsCodeHistory:
    obj = ItemHsCodeHistory(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get_current_hs_code(db: Session, item_id: UUID, jurisdiction_country_id: UUID) -> ItemHsCodeHistory | None:
    return (
        db.query(ItemHsCodeHistory)
        .filter(
            ItemHsCodeHistory.item_id == item_id,
            ItemHsCodeHistory.jurisdiction_country_id == jurisdiction_country_id,
            ItemHsCodeHistory.is_current.is_(True),
        )
        .first()
    )


def get_hs_history(db: Session, item_id: UUID) -> list[ItemHsCodeHistory]:
    return (
        db.query(ItemHsCodeHistory)
        .filter(ItemHsCodeHistory.item_id == item_id)
        .order_by(ItemHsCodeHistory.created_at.desc())
        .all()
    )


def update_hs_code(db: Session, obj: ItemHsCodeHistory, data: dict) -> ItemHsCodeHistory:
    for k, v in data.items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj
