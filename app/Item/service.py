import uuid as uuid_lib
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.Item import repository as repo
from app.Item.schemas import ItemCreate, ItemUpdate, ProposalCreate, ProposalDecision, ErpMappingCreate, HsCodeCreate
from app.models.item_master import ItemMaster
from app.models.item_hs_code_history import ItemHsCodeHistory

_ATTRIBUTE_FIELD = {"COMPOSITION": "composition", "MATERIAL": "material", "END_USE": "end_use"}
_VALID_MAPPING_TYPES = {"TENANT_PART_NUMBER", "CUSTOMER_PART_NUMBER", "SUPPLIER_PART_NUMBER"}


def create_item(db: Session, item_in: ItemCreate, tenant_id: UUID, organization_id: UUID) -> ItemMaster:
    if repo.get_item_by_code(db, tenant_id, item_in.item_code):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Item code already exists for this tenant.")
    if item_in.is_dangerous_good and not item_in.dg_un_number:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="dg_un_number is required when is_dangerous_good is true.")
    data = item_in.model_dump()
    data.update({"tenant_id": tenant_id, "organization_id": organization_id, "status": "ACTIVE",
                 "ai_proposals": [], "erp_mappings": []})
    return repo.create_item(db, data)


def get_item(db: Session, item_id: UUID, organization_id: UUID) -> ItemMaster:
    obj = repo.get_item(db, item_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Item not found")
    if obj.organization_id != organization_id:
        raise HTTPException(status_code=403, detail="Not authorized to access this item")
    return obj


def get_items(db: Session, organization_id: UUID, skip: int = 0, limit: int = 100) -> list[ItemMaster]:
    return repo.get_items(db, organization_id, skip, limit)


def update_item(db: Session, item_id: UUID, item_in: ItemUpdate, organization_id: UUID) -> ItemMaster:
    obj = get_item(db, item_id, organization_id)
    return repo.update_item(db, obj, item_in.model_dump(exclude_unset=True))


def add_proposal(db: Session, item_id: UUID, prop_in: ProposalCreate, organization_id: UUID) -> ItemMaster:
    if prop_in.attribute_type not in _ATTRIBUTE_FIELD:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"attribute_type must be one of {sorted(_ATTRIBUTE_FIELD)}.")
    obj = get_item(db, item_id, organization_id)
    proposals = list(obj.ai_proposals or [])
    proposals.append({
        "proposal_id": str(uuid_lib.uuid4()),
        "attribute_type": prop_in.attribute_type,
        "proposed_value": prop_in.proposed_value,
        "confidence_score": prop_in.confidence_score,
        "source_model": prop_in.source_model,
        "status": "PROPOSED",
        "confirmed_value": None, "confirmed_by": None, "confirmed_at": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return repo.update_item(db, obj, {"ai_proposals": proposals}, jsonb_fields={"ai_proposals"})


def _find_proposal(obj: ItemMaster, proposal_id: str) -> dict:
    for p in (obj.ai_proposals or []):
        if p.get("proposal_id") == proposal_id:
            return p
    raise HTTPException(status_code=404, detail="Proposal not found on this item.")


def confirm_proposal(db: Session, item_id: UUID, proposal_id: str, decision: ProposalDecision, organization_id: UUID, user_id: UUID) -> ItemMaster:
    obj = get_item(db, item_id, organization_id)
    proposals = list(obj.ai_proposals or [])
    prop = _find_proposal(obj, proposal_id)
    if prop["status"] != "PROPOSED":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Proposal is already {prop['status']}.")
    value = decision.confirmed_value or prop["proposed_value"]
    prop.update({"status": "CONFIRMED", "confirmed_value": value,
                 "confirmed_by": str(user_id), "confirmed_at": datetime.now(timezone.utc).isoformat()})
    field = _ATTRIBUTE_FIELD[prop["attribute_type"]]
    return repo.update_item(db, obj, {"ai_proposals": proposals, field: value}, jsonb_fields={"ai_proposals"})


def reject_proposal(db: Session, item_id: UUID, proposal_id: str, organization_id: UUID, user_id: UUID) -> ItemMaster:
    obj = get_item(db, item_id, organization_id)
    proposals = list(obj.ai_proposals or [])
    prop = _find_proposal(obj, proposal_id)
    if prop["status"] != "PROPOSED":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Proposal is already {prop['status']}.")
    prop.update({"status": "REJECTED", "confirmed_by": str(user_id),
                 "confirmed_at": datetime.now(timezone.utc).isoformat()})
    # Rejected proposals never write through to the item fields.
    return repo.update_item(db, obj, {"ai_proposals": proposals}, jsonb_fields={"ai_proposals"})


def add_erp_mapping(db: Session, item_id: UUID, map_in: ErpMappingCreate, organization_id: UUID) -> ItemMaster:
    if map_in.mapping_type not in _VALID_MAPPING_TYPES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"mapping_type must be one of {sorted(_VALID_MAPPING_TYPES)}.")
    obj = get_item(db, item_id, organization_id)
    mappings = list(obj.erp_mappings or [])
    entry = map_in.model_dump()
    if entry.get("external_party_id") is not None:
        entry["external_party_id"] = str(entry["external_party_id"])
    if entry["is_primary"]:
        for m in mappings:
            if m.get("mapping_type") == entry["mapping_type"]:
                m["is_primary"] = False
    mappings.append(entry)
    return repo.update_item(db, obj, {"erp_mappings": mappings}, jsonb_fields={"erp_mappings"})


def record_hs_code(db: Session, item_id: UUID, hs_in: HsCodeCreate, organization_id: UUID, user_id: UUID) -> ItemHsCodeHistory:
    get_item(db, item_id, organization_id)
    current = repo.get_current_hs_code(db, item_id, hs_in.jurisdiction_country_id)
    if current is not None:
        if hs_in.effective_from <= current.effective_from:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New effective_from must be after the current classification's effective_from.")
        repo.update_hs_code(db, current, {"is_current": False, "effective_to": hs_in.effective_from - timedelta(days=1)})
    data = hs_in.model_dump()
    data.update({"item_id": item_id, "is_current": True, "classified_by": user_id})
    return repo.create_hs_code(db, data)


def get_hs_history(db: Session, item_id: UUID, organization_id: UUID) -> list[ItemHsCodeHistory]:
    get_item(db, item_id, organization_id)
    return repo.get_hs_history(db, item_id)
