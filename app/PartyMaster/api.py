from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from typing import Optional
from app.api.dependencies import get_db, get_current_user
from app.PartyMaster import service as party_service
from app.PartyMaster.schemas import (
    PartyCreate, PartyUpdate, PartyResponse,
    OwnershipLinkCreate, OwnershipLinkResponse,
)
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()


@router.post("", response_model=StandardResponse)
def create_party(
    party_in: PartyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    party = party_service.create_party(
        db, party_in, tenant_id=current_user.tenant_id, organization_id=current_user.organization_id
    )
    return StandardResponse(success=True, message="Party created successfully", data=PartyResponse.model_validate(party).model_dump())


@router.get("", response_model=StandardResponse)
def list_parties(
    role: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # role filter uses JSONB containment on the roles array,
    # e.g. GET /parties?role=CHA
    parties = party_service.get_parties(db, organization_id=current_user.organization_id, role=role, skip=skip, limit=limit)
    return StandardResponse(success=True, message="Parties fetched successfully", data=[PartyResponse.model_validate(p).model_dump() for p in parties])


@router.post("/ownership-links", response_model=StandardResponse)
def create_ownership_link(
    link_in: OwnershipLinkCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    link = party_service.create_ownership_link(db, link_in, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Ownership link created successfully", data=OwnershipLinkResponse.model_validate(link).model_dump())


@router.get("/{party_id}", response_model=StandardResponse)
def get_party(
    party_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    party = party_service.get_party(db, party_id, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Party fetched successfully", data=PartyResponse.model_validate(party).model_dump())


@router.put("/{party_id}", response_model=StandardResponse)
def update_party(
    party_id: UUID,
    party_in: PartyUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    updated = party_service.update_party(db, party_id, party_in, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Party updated successfully", data=PartyResponse.model_validate(updated).model_dump())


@router.get("/{party_id}/ownership-links", response_model=StandardResponse)
def get_ownership_links(
    party_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    links = party_service.get_links_for_party(db, party_id, organization_id=current_user.organization_id)
    return StandardResponse(success=True, message="Ownership links fetched successfully", data=[OwnershipLinkResponse.model_validate(l).model_dump() for l in links])
