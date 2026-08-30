from sqlalchemy.orm import Session
from uuid import UUID
from app.models.dangerous_goods_master import DangerousGoodsMaster


def create(db: Session, data: dict) -> DangerousGoodsMaster:
    obj = DangerousGoodsMaster(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


def get(db: Session, dg_id: UUID) -> DangerousGoodsMaster | None:
    return db.query(DangerousGoodsMaster).filter(DangerousGoodsMaster.dg_id == dg_id).first()


def get_by_un_number(db: Session, country_pack_code: str, un_number: str) -> DangerousGoodsMaster | None:
    return (
        db.query(DangerousGoodsMaster)
        .filter(DangerousGoodsMaster.country_pack_code == country_pack_code,
                DangerousGoodsMaster.un_number == un_number)
        .first()
    )


def list_all(db: Session, country_pack_code: str | None = None, imdg_class: str | None = None, skip: int = 0, limit: int = 200) -> list[DangerousGoodsMaster]:
    q = db.query(DangerousGoodsMaster)
    if country_pack_code:
        q = q.filter(DangerousGoodsMaster.country_pack_code == country_pack_code)
    if imdg_class:
        q = q.filter(DangerousGoodsMaster.imdg_class == imdg_class)
    return q.offset(skip).limit(limit).all()


def update(db: Session, obj: DangerousGoodsMaster, data: dict) -> DangerousGoodsMaster:
    for k, v in data.items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj
