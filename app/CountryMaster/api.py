from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from app.api.dependencies import get_db, get_current_user
from app.CountryMaster import service as country_service
from app.CountryMaster.schemas import CountryCreate, CountryUpdate, CountryResponse
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()


@router.post("", response_model=StandardResponse)
def create_country(
    country_in: CountryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    country = country_service.create_country(db, country_in)
    return StandardResponse(
        success=True,
        message="Country created successfully",
        data=CountryResponse.model_validate(country).model_dump()
    )


@router.get("", response_model=StandardResponse)
def list_countries(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    countries = country_service.get_countries(db, skip=skip, limit=limit)
    return StandardResponse(
        success=True,
        message="Countries fetched successfully",
        data=[CountryResponse.model_validate(c).model_dump() for c in countries]
    )


@router.get("/{country_id}", response_model=StandardResponse)
def get_country(
    country_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    country = country_service.get_country(db, country_id)
    return StandardResponse(
        success=True,
        message="Country fetched successfully",
        data=CountryResponse.model_validate(country).model_dump()
    )


@router.put("/{country_id}", response_model=StandardResponse)
def update_country(
    country_id: UUID,
    country_in: CountryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    updated_country = country_service.update_country(db, country_id, country_in)
    return StandardResponse(
        success=True,
        message="Country updated successfully",
        data=CountryResponse.model_validate(updated_country).model_dump()
    )