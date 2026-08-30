from sqlalchemy.orm import Session
from uuid import UUID
from app.models.CountryMaster import CountryMaster


def create_country(db: Session, country_data: dict) -> CountryMaster:
    db_country = CountryMaster(**country_data)
    db.add(db_country)
    db.commit()
    db.refresh(db_country)
    return db_country


def get_country(db: Session, country_id: UUID) -> CountryMaster | None:
    return db.query(CountryMaster).filter(CountryMaster.country_id == country_id).first()


def get_country_by_iso_code(db: Session, iso_code: str) -> CountryMaster | None:
    return db.query(CountryMaster).filter(CountryMaster.iso_code == iso_code).first()


def get_countries(db: Session, skip: int = 0, limit: int = 100) -> list[CountryMaster]:
    return db.query(CountryMaster).offset(skip).limit(limit).all()


def update_country(db: Session, db_country: CountryMaster, update_data: dict) -> CountryMaster:
    for key, value in update_data.items():
        setattr(db_country, key, value)
    db.commit()
    db.refresh(db_country)
    return db_country