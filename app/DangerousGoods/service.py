from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.DangerousGoods import repository as repo
from app.DangerousGoods.schemas import DgCreate, DgUpdate
from app.models.dangerous_goods_master import DangerousGoodsMaster


def create(db: Session, d_in: DgCreate) -> DangerousGoodsMaster:
    un = d_in.un_number.upper()
    if repo.get_by_un_number(db, d_in.country_pack_code, un):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This UN number already exists in this country pack.")
    data = d_in.model_dump()
    data.update({"un_number": un, "status": "ACTIVE"})
    return repo.create(db, data)


def get(db: Session, dg_id: UUID) -> DangerousGoodsMaster:
    obj = repo.get(db, dg_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Dangerous goods entry not found")
    return obj


def list_all(db: Session, country_pack_code: str | None = None, imdg_class: str | None = None, skip: int = 0, limit: int = 200) -> list[DangerousGoodsMaster]:
    return repo.list_all(db, country_pack_code, imdg_class, skip, limit)


def update(db: Session, dg_id: UUID, d_in: DgUpdate) -> DangerousGoodsMaster:
    obj = get(db, dg_id)
    return repo.update(db, obj, d_in.model_dump(exclude_unset=True))
