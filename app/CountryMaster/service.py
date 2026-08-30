from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.CountryMaster import repository as country_repo
from app.CountryMaster.schemas import CountryCreate, CountryUpdate
from app.models.CountryMaster import CountryMaster


def create_country(db: Session, country_in: CountryCreate) -> CountryMaster:
    existing_country = country_repo.get_country_by_iso_code(db, iso_code=country_in.iso_code)
    if existing_country:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Country with this ISO code already exists."
        )

    country_data = country_in.model_dump()
    country_data["status"] = "ACTIVE"
    return country_repo.create_country(db, country_data)


def get_country(db: Session, country_id: UUID) -> CountryMaster:
    country = country_repo.get_country(db, country_id)
    if not country:
        raise HTTPException(status_code=404, detail="Country not found")
    return country


def get_countries(db: Session, skip: int = 0, limit: int = 100) -> list[CountryMaster]:
    return country_repo.get_countries(db, skip=skip, limit=limit)


def update_country(db: Session, country_id: UUID, country_in: CountryUpdate) -> CountryMaster:
    db_country = get_country(db, country_id)
    update_data = country_in.model_dump(exclude_unset=True)
    return country_repo.update_country(db, db_country, update_data)