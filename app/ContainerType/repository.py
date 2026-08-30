from sqlalchemy.orm import Session
from uuid import UUID
from app.models.ContainerTypeMaster import ContainerTypeMaster


def create_container_type(db: Session, data: dict) -> ContainerTypeMaster:
    db_type = ContainerTypeMaster(**data)
    db.add(db_type)
    db.commit()
    db.refresh(db_type)
    return db_type


def get_container_type(db: Session, container_type_id: UUID) -> ContainerTypeMaster | None:
    return db.query(ContainerTypeMaster).filter(ContainerTypeMaster.container_type_id == container_type_id).first()


def get_by_iso_code(db: Session, iso_size_type_code: str) -> ContainerTypeMaster | None:
    return db.query(ContainerTypeMaster).filter(ContainerTypeMaster.iso_size_type_code == iso_size_type_code).first()


def get_container_types(db: Session, skip: int = 0, limit: int = 100) -> list[ContainerTypeMaster]:
    return db.query(ContainerTypeMaster).offset(skip).limit(limit).all()


def update_container_type(db: Session, db_type: ContainerTypeMaster, update_data: dict) -> ContainerTypeMaster:
    for key, value in update_data.items():
        setattr(db_type, key, value)
    db.commit()
    db.refresh(db_type)
    return db_type