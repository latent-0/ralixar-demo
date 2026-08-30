from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.Uqc import repository as repo
from app.Uqc.schemas import UqcCreate, UqcUpdate, MappingCreate
from app.models.uqc_master import UqcMaster


def create(db: Session, u_in: UqcCreate) -> UqcMaster:
    if repo.get_by_code(db, u_in.country_pack_code, u_in.uqc_code.upper()):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This UQC code already exists in this country pack.")
    data = u_in.model_dump()
    data.update({"uqc_code": data["uqc_code"].upper(), "status": "ACTIVE", "unit_mappings": []})
    return repo.create(db, data)


def get(db: Session, uqc_id: UUID) -> UqcMaster:
    obj = repo.get(db, uqc_id)
    if not obj:
        raise HTTPException(status_code=404, detail="UQC not found")
    return obj


def list_all(db: Session, country_pack_code: str | None = None, skip: int = 0, limit: int = 200) -> list[UqcMaster]:
    return repo.list_all(db, country_pack_code, skip, limit)


def update(db: Session, uqc_id: UUID, u_in: UqcUpdate) -> UqcMaster:
    obj = get(db, uqc_id)
    return repo.update(db, obj, u_in.model_dump(exclude_unset=True))


def add_mapping(db: Session, uqc_id: UUID, m_in: MappingCreate, organization_id: UUID) -> UqcMaster:
    obj = get(db, uqc_id)
    mappings = list(obj.unit_mappings or [])
    org_value = None if m_in.is_global else str(organization_id)
    normalized = m_in.source_unit_code.strip().upper()
    for m in mappings:
        if m.get("source_unit_code", "").upper() == normalized and m.get("organization_id") == org_value:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This unit mapping already exists at this scope.")
    mappings.append({"source_unit_code": m_in.source_unit_code.strip(), "organization_id": org_value})
    return repo.update(db, obj, {"unit_mappings": mappings}, touch_mappings=True)


def resolve(db: Session, source_unit_code: str, organization_id: UUID, country_pack_code: str = "IN") -> UqcMaster:
    """
    Org-specific mapping wins over global (organization_id null) mapping.
    No match = hard 404: an unmappable unit blocks the declaration.
    """
    normalized = source_unit_code.strip().upper()
    org_value = str(organization_id)
    candidates = repo.list_all(db, country_pack_code, 0, 10000)

    org_hit = None
    global_hit = None
    for uqc in candidates:
        for m in (uqc.unit_mappings or []):
            if m.get("source_unit_code", "").upper() == normalized:
                if m.get("organization_id") == org_value and org_hit is None:
                    org_hit = uqc
                elif m.get("organization_id") is None and global_hit is None:
                    global_hit = uqc
    result = org_hit or global_hit
    if result is None:
        raise HTTPException(status_code=404, detail=f"No UQC mapping found for unit '{source_unit_code}' - declaration is blocked until a mapping is added.")
    return result
