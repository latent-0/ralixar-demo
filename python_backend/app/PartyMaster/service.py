import re
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.PartyMaster import repository as party_repo
from app.PartyMaster.schemas import PartyCreate, PartyUpdate, OwnershipLinkCreate
from app.models.party_master import PartyMaster
from app.models.party_ownership_link import PartyOwnershipLink

_VALID_ROLES = {
    "SHIPPER", "CONSIGNEE", "NOTIFY_PARTY", "CHA", "CARRIER",
    "VENDOR", "CUSTOMER", "BANK", "TRANSPORTER", "FREIGHT_FORWARDER",
}
_VALID_RELATIONSHIP_TYPES = {"SUBSIDIARY", "BRANCH", "GROUP_COMPANY", "JOINT_VENTURE"}

_PAN_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")
_IEC_RE = re.compile(r"^[A-Za-z0-9]{10}$")
_GSTIN_RE = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")

# GSTIN checksum per the published GSTN algorithm.
# CAVEAT (must be preserved in docs): this is structural + checksum
# validation only, self-consistency-tested - it does NOT verify the GSTIN
# against GSTN's live registry.
_GSTIN_CHARSET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _gstin_checksum_ok(gstin: str) -> bool:
    total = 0
    for i, ch in enumerate(gstin[:14]):
        val = _GSTIN_CHARSET.index(ch)
        factor = 2 if i % 2 else 1
        product = val * factor
        total += product // 36 + product % 36
    check = (36 - total % 36) % 36
    return gstin[14] == _GSTIN_CHARSET[check]


def _validate_identifiers(gstin: str | None, iec: str | None, pan: str | None) -> dict:
    verification: dict = {}
    now = datetime.now(timezone.utc).isoformat()

    if gstin is not None:
        gstin = gstin.upper()
        if not _GSTIN_RE.match(gstin):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="GSTIN fails structural validation (15-char format).")
        if not _gstin_checksum_ok(gstin):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="GSTIN checksum is invalid.")
        verification["gstin"] = {"status": "STRUCTURALLY_VALID", "checked_at": now}

    if pan is not None:
        pan = pan.upper()
        if not _PAN_RE.match(pan):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="PAN fails structural validation (AAAAA9999A format).")
        verification["pan"] = {"status": "STRUCTURALLY_VALID", "checked_at": now}
        # Cross-check: GSTIN chars 3-12 embed the PAN
        if gstin is not None and gstin[2:12] != pan:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="GSTIN does not embed the provided PAN (chars 3-12 must match).")

    if iec is not None:
        if not _IEC_RE.match(iec):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="IEC fails structural validation (10 alphanumeric).")
        verification["iec"] = {"status": "STRUCTURALLY_VALID", "checked_at": now}

    return verification


def _validate_roles(roles: list[str]) -> None:
    if not roles:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="A party must have at least one role.")
    invalid = set(roles) - _VALID_ROLES
    if invalid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid roles {sorted(invalid)}. Valid roles: {sorted(_VALID_ROLES)}."
        )


def create_party(db: Session, party_in: PartyCreate, tenant_id: UUID, organization_id: UUID) -> PartyMaster:
    _validate_roles(party_in.roles)

    existing = party_repo.get_party_by_code(db, organization_id=organization_id, party_code=party_in.party_code)
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="A party with this code already exists in this organization.")

    verification = _validate_identifiers(party_in.gstin, party_in.iec, party_in.pan)

    data = party_in.model_dump()
    if data.get("gstin"):
        data["gstin"] = data["gstin"].upper()
    if data.get("pan"):
        data["pan"] = data["pan"].upper()
    data["tenant_id"] = tenant_id
    data["organization_id"] = organization_id
    data["identifier_verification"] = verification or None
    data["status"] = "ACTIVE"
    return party_repo.create_party(db, data)


def get_party(db: Session, party_id: UUID, organization_id: UUID) -> PartyMaster:
    party = party_repo.get_party(db, party_id)
    if not party:
        raise HTTPException(status_code=404, detail="Party not found")
    if party.organization_id != organization_id:
        raise HTTPException(status_code=403, detail="Not authorized to access this party")
    return party


def get_parties(db: Session, organization_id: UUID, role: str | None = None, skip: int = 0, limit: int = 100) -> list[PartyMaster]:
    if role is not None and role not in _VALID_ROLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid role filter '{role}'. Valid roles: {sorted(_VALID_ROLES)}."
        )
    return party_repo.get_parties(db, organization_id=organization_id, role=role, skip=skip, limit=limit)


def update_party(db: Session, party_id: UUID, party_in: PartyUpdate, organization_id: UUID) -> PartyMaster:
    party = get_party(db, party_id, organization_id)
    update_data = party_in.model_dump(exclude_unset=True)

    if "roles" in update_data:
        _validate_roles(update_data["roles"])

    # Re-validate identifiers if any changed; validate the resulting
    # combination (new value merged over current) so the GSTIN<->PAN
    # cross-check runs against what will actually be stored.
    identifier_fields = {"gstin", "iec", "pan"}
    if identifier_fields & update_data.keys():
        merged_gstin = update_data.get("gstin", party.gstin)
        merged_iec = update_data.get("iec", party.iec)
        merged_pan = update_data.get("pan", party.pan)
        verification = _validate_identifiers(merged_gstin, merged_iec, merged_pan)
        existing_verification = dict(party.identifier_verification or {})
        existing_verification.update(verification)
        update_data["identifier_verification"] = existing_verification
        if update_data.get("gstin"):
            update_data["gstin"] = update_data["gstin"].upper()
        if update_data.get("pan"):
            update_data["pan"] = update_data["pan"].upper()

    return party_repo.update_party(db, party, update_data)


def create_ownership_link(db: Session, link_in: OwnershipLinkCreate, organization_id: UUID) -> PartyOwnershipLink:
    if link_in.relationship_type not in _VALID_RELATIONSHIP_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"relationship_type must be one of {sorted(_VALID_RELATIONSHIP_TYPES)}."
        )
    if link_in.parent_party_id == link_in.child_party_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="A party cannot own itself.")
    if link_in.ownership_percent is not None and not (0 < link_in.ownership_percent <= 100):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="ownership_percent must be between 0 and 100.")

    # Both parties must exist and belong to the caller's org
    get_party(db, link_in.parent_party_id, organization_id)
    get_party(db, link_in.child_party_id, organization_id)

    existing = party_repo.get_ownership_link(db, link_in.parent_party_id, link_in.child_party_id)
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This ownership link already exists.")

    # Prevent the direct reverse edge (A owns B while B owns A)
    reverse = party_repo.get_ownership_link(db, link_in.child_party_id, link_in.parent_party_id)
    if reverse:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reverse ownership link already exists - this would create a cycle.")

    return party_repo.create_ownership_link(db, link_in.model_dump())


def get_links_for_party(db: Session, party_id: UUID, organization_id: UUID) -> list[PartyOwnershipLink]:
    get_party(db, party_id, organization_id)
    return party_repo.get_links_for_party(db, party_id)
