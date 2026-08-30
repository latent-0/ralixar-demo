from sqlalchemy.orm import Session
from uuid import UUID
from app.models.party_master import PartyMaster
from app.models.party_ownership_link import PartyOwnershipLink


def create_party(db: Session, data: dict) -> PartyMaster:
    db_party = PartyMaster(**data)
    db.add(db_party)
    db.commit()
    db.refresh(db_party)
    return db_party


def get_party(db: Session, party_id: UUID) -> PartyMaster | None:
    return db.query(PartyMaster).filter(PartyMaster.party_id == party_id).first()


def get_party_by_code(db: Session, organization_id: UUID, party_code: str) -> PartyMaster | None:
    return (
        db.query(PartyMaster)
        .filter(PartyMaster.organization_id == organization_id, PartyMaster.party_code == party_code)
        .first()
    )


def get_parties(
    db: Session,
    organization_id: UUID,
    role: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[PartyMaster]:
    query = db.query(PartyMaster).filter(PartyMaster.organization_id == organization_id)
    if role is not None:
        # JSONB containment: roles array contains this role
        query = query.filter(PartyMaster.roles.contains([role]))
    return query.offset(skip).limit(limit).all()


def update_party(db: Session, db_party: PartyMaster, update_data: dict) -> PartyMaster:
    for key, value in update_data.items():
        setattr(db_party, key, value)
    db.commit()
    db.refresh(db_party)
    return db_party


def create_ownership_link(db: Session, data: dict) -> PartyOwnershipLink:
    db_link = PartyOwnershipLink(**data)
    db.add(db_link)
    db.commit()
    db.refresh(db_link)
    return db_link


def get_ownership_link(db: Session, parent_party_id: UUID, child_party_id: UUID) -> PartyOwnershipLink | None:
    return (
        db.query(PartyOwnershipLink)
        .filter(
            PartyOwnershipLink.parent_party_id == parent_party_id,
            PartyOwnershipLink.child_party_id == child_party_id,
        )
        .first()
    )


def get_links_for_party(db: Session, party_id: UUID) -> list[PartyOwnershipLink]:
    return (
        db.query(PartyOwnershipLink)
        .filter(
            (PartyOwnershipLink.parent_party_id == party_id)
            | (PartyOwnershipLink.child_party_id == party_id)
        )
        .all()
    )
