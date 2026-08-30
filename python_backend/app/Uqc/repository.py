from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified
from uuid import UUID
from app.models.uqc_master import UqcMaster


def create(db: Session, data: dict) -> UqcMaster:
    obj = UqcMaster(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get(db: Session, uqc_id: UUID) -> UqcMaster | None:
    return db.query(UqcMaster).filter(UqcMaster.uqc_id == uqc_id).first()


def get_by_code(db: Session, country_pack_code: str, uqc_code: str) -> UqcMaster | None:
    return (
        db.query(UqcMaster)
        .filter(UqcMaster.country_pack_code == country_pack_code, UqcMaster.uqc_code == uqc_code)
        .first()
    )


def list_all(db: Session, country_pack_code: str | None = None, skip: int = 0, limit: int = 200) -> list[UqcMaster]:
    q = db.query(UqcMaster)
    if country_pack_code:
        q = q.filter(UqcMaster.country_pack_code == country_pack_code)
    return q.offset(skip).limit(limit).all()


def update(db: Session, obj: UqcMaster, data: dict, touch_mappings: bool = False) -> UqcMaster:
    for k, v in data.items():
        setattr(obj, k, v)
    if touch_mappings:
        flag_modified(obj, "unit_mappings")
    db.commit()
    db.refresh(obj)
    return obj
