from datetime import datetime, timezone, timedelta, date
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.Contract import repository as repo
from app.Contract.schemas import ContractCreate, ContractAmend, ContractUpdate, RateLineCreate, SurchargeCreate
from app.models.contract import Contract
from app.models.contract_rate_line import ContractRateLine
from app.PartyMaster import service as party_service

_VALID_MODES = {"OCEAN", "AIR", "ROAD"}


def _json_date(v):
    return v.isoformat() if v is not None else None


def create(db: Session, c_in: ContractCreate, tenant_id: UUID, organization_id: UUID) -> Contract:
    if c_in.mode not in _VALID_MODES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"mode must be one of {sorted(_VALID_MODES)}.")
    if repo.get_active_by_code(db, organization_id, c_in.contract_code):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="A DRAFT/ACTIVE contract with this code already exists.")
    party_service.get_party(db, c_in.counterparty_party_id, organization_id)
    data = c_in.model_dump()
    data.update({"tenant_id": tenant_id, "organization_id": organization_id, "status": "DRAFT",
                 "surcharges": [], "amendment_history": []})
    return repo.create(db, data)


def get(db: Session, contract_id: UUID, organization_id: UUID) -> Contract:
    obj = repo.get(db, contract_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Contract not found")
    if obj.organization_id != organization_id:
        raise HTTPException(status_code=403, detail="Not authorized to access this contract")
    return obj


def list_all(db: Session, organization_id: UUID, status_filter: str | None = None, skip: int = 0, limit: int = 100) -> list[Contract]:
    return repo.list_all(db, organization_id, status_filter, skip, limit)


def resolve(db: Session, organization_id: UUID, contract_code: str, as_of: date) -> Contract:
    obj = repo.resolve_for_date(db, organization_id, contract_code, as_of)
    if not obj:
        raise HTTPException(status_code=404, detail=f"No contract version of '{contract_code}' is in force on {as_of}.")
    return obj


def update(db: Session, contract_id: UUID, c_in: ContractUpdate, organization_id: UUID) -> Contract:
    obj = get(db, contract_id, organization_id)
    if obj.status != "DRAFT":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only DRAFT contracts can be edited - amend an ACTIVE contract instead.")
    return repo.update(db, obj, c_in.model_dump(exclude_unset=True))


def add_rate_line(db: Session, contract_id: UUID, rl_in: RateLineCreate, organization_id: UUID) -> ContractRateLine:
    obj = get(db, contract_id, organization_id)
    if obj.status != "DRAFT":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Rate lines can only be added to DRAFT contracts.")
    data = rl_in.model_dump()
    data["contract_id"] = contract_id
    return repo.create_rate_line(db, data)


def list_rate_lines(db: Session, contract_id: UUID, organization_id: UUID) -> list[ContractRateLine]:
    get(db, contract_id, organization_id)
    return repo.list_rate_lines(db, contract_id)


def add_surcharge(db: Session, contract_id: UUID, s_in: SurchargeCreate, organization_id: UUID) -> Contract:
    obj = get(db, contract_id, organization_id)
    if obj.status != "DRAFT":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Surcharges can only be added to DRAFT contracts.")
    surcharges = list(obj.surcharges or [])
    if any(s.get("surcharge_code") == s_in.surcharge_code for s in surcharges):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="A surcharge with this code already exists on the contract.")
    entry = s_in.model_dump()
    entry["rate_amount"] = str(entry["rate_amount"]) if entry.get("rate_amount") is not None else None
    entry["effective_from"] = _json_date(entry.get("effective_from"))
    entry["effective_to"] = _json_date(entry.get("effective_to"))
    surcharges.append(entry)
    return repo.update(db, obj, {"surcharges": surcharges}, jsonb_fields={"surcharges"})


def amend(db: Session, contract_id: UUID, a_in: ContractAmend, organization_id: UUID, tenant_id: UUID) -> Contract:
    prev = get(db, contract_id, organization_id)
    if prev.status != "ACTIVE":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only ACTIVE contracts can be amended.")
    data = {
        "tenant_id": tenant_id, "organization_id": organization_id,
        "contract_code": prev.contract_code,
        "counterparty_party_id": prev.counterparty_party_id,
        "mode": prev.mode, "contract_type": prev.contract_type,
        "validity_from": a_in.validity_from, "validity_to": a_in.validity_to,
        "free_time_terms": a_in.free_time_terms if a_in.free_time_terms is not None else prev.free_time_terms,
        "version_label": a_in.version_label,
        "amended_from_contract_id": prev.contract_id,
        "status": "DRAFT", "surcharges": [], "amendment_history": [],
    }
    return repo.create(db, data)


def _rate_line_key(rl: ContractRateLine) -> str:
    return f"{rl.origin_node_id}|{rl.destination_node_id}|{rl.equipment_type}|{rl.rate_basis}"


def _rate_line_payload(rl: ContractRateLine) -> dict:
    return {"rate_amount": str(rl.rate_amount), "currency": rl.currency,
            "effective_from": _json_date(rl.effective_from), "effective_to": _json_date(rl.effective_to)}


def activate(db: Session, contract_id: UUID, organization_id: UUID, user_id: UUID) -> Contract:
    obj = get(db, contract_id, organization_id)
    if obj.status != "DRAFT":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Contract is {obj.status}; only DRAFT can be activated.")

    amendment_history: list[dict] = []
    prev = repo.get(db, obj.amended_from_contract_id) if obj.amended_from_contract_id else None
    if prev is not None:
        prev_id = str(prev.contract_id)
        # HEADER diff
        for field in ("validity_from", "validity_to", "contract_type"):
            old_v, new_v = getattr(prev, field), getattr(obj, field)
            if old_v != new_v:
                amendment_history.append({"change_scope": "HEADER", "change_type": "MODIFIED", "reference_key": field,
                                          "old_payload": {"value": _json_date(old_v) if hasattr(old_v, "isoformat") else old_v},
                                          "new_payload": {"value": _json_date(new_v) if hasattr(new_v, "isoformat") else new_v},
                                          "previous_contract_id": prev_id})
        if (prev.free_time_terms or None) != (obj.free_time_terms or None):
            amendment_history.append({"change_scope": "HEADER", "change_type": "MODIFIED", "reference_key": "free_time_terms",
                                      "old_payload": {"value": prev.free_time_terms}, "new_payload": {"value": obj.free_time_terms},
                                      "previous_contract_id": prev_id})
        # RATE_LINE diff
        old_lines = {_rate_line_key(rl): _rate_line_payload(rl) for rl in repo.list_rate_lines(db, prev.contract_id)}
        new_lines = {_rate_line_key(rl): _rate_line_payload(rl) for rl in repo.list_rate_lines(db, obj.contract_id)}
        for key in new_lines.keys() - old_lines.keys():
            amendment_history.append({"change_scope": "RATE_LINE", "change_type": "ADDED", "reference_key": key,
                                      "old_payload": None, "new_payload": new_lines[key], "previous_contract_id": prev_id})
        for key in old_lines.keys() - new_lines.keys():
            amendment_history.append({"change_scope": "RATE_LINE", "change_type": "REMOVED", "reference_key": key,
                                      "old_payload": old_lines[key], "new_payload": None, "previous_contract_id": prev_id})
        for key in new_lines.keys() & old_lines.keys():
            if new_lines[key] != old_lines[key]:
                amendment_history.append({"change_scope": "RATE_LINE", "change_type": "MODIFIED", "reference_key": key,
                                          "old_payload": old_lines[key], "new_payload": new_lines[key], "previous_contract_id": prev_id})
        # SURCHARGE diff (JSONB vs JSONB, keyed by surcharge_code)
        old_s = {s["surcharge_code"]: s for s in (prev.surcharges or [])}
        new_s = {s["surcharge_code"]: s for s in (obj.surcharges or [])}
        for key in new_s.keys() - old_s.keys():
            amendment_history.append({"change_scope": "SURCHARGE", "change_type": "ADDED", "reference_key": key,
                                      "old_payload": None, "new_payload": new_s[key], "previous_contract_id": prev_id})
        for key in old_s.keys() - new_s.keys():
            amendment_history.append({"change_scope": "SURCHARGE", "change_type": "REMOVED", "reference_key": key,
                                      "old_payload": old_s[key], "new_payload": None, "previous_contract_id": prev_id})
        for key in new_s.keys() & old_s.keys():
            if new_s[key] != old_s[key]:
                amendment_history.append({"change_scope": "SURCHARGE", "change_type": "MODIFIED", "reference_key": key,
                                          "old_payload": old_s[key], "new_payload": new_s[key], "previous_contract_id": prev_id})

        repo.update(db, prev, {"status": "SUPERSEDED",
                               "validity_to": obj.validity_from - timedelta(days=1)})

    return repo.update(db, obj,
                       {"status": "ACTIVE", "activated_by": user_id,
                        "activated_at": datetime.now(timezone.utc),
                        "amendment_history": amendment_history},
                       jsonb_fields={"amendment_history"})
