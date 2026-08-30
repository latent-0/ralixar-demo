from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from app.api.dependencies import get_db, get_current_user
from app.ContainerType import service as container_type_service
from app.ContainerType.schemas import (
    ContainerTypeCreate, ContainerTypeUpdate, ContainerTypeResponse,
    ContainerNumberValidateRequest, ContainerNumberValidateResponse,
)
from app.auth.schemas import StandardResponse
from app.models.user import User

router = APIRouter()


@router.post("/validate-number", response_model=StandardResponse)
def validate_container_number(
    validate_in: ContainerNumberValidateRequest,
    current_user: User = Depends(get_current_user)
):
    # AC3 - no DB lookup needed, pure ISO 6346 check-digit algorithm
    result = container_type_service.validate_container_number(validate_in.container_number)
    return StandardResponse(
        success=True,
        message="Container number validated",
        data=result.model_dump()
    )


@router.post("", response_model=StandardResponse)
def create_container_type(
    type_in: ContainerTypeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    container_type = container_type_service.create_container_type(db, type_in)
    return StandardResponse(success=True, message="Container type created successfully", data=ContainerTypeResponse.model_validate(container_type).model_dump())


@router.get("", response_model=StandardResponse)
def list_container_types(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    types = container_type_service.get_container_types(db, skip=skip, limit=limit)
    return StandardResponse(success=True, message="Container types fetched successfully", data=[ContainerTypeResponse.model_validate(t).model_dump() for t in types])


@router.get("/{container_type_id}", response_model=StandardResponse)
def get_container_type(
    container_type_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    container_type = container_type_service.get_container_type(db, container_type_id)
    return StandardResponse(success=True, message="Container type fetched successfully", data=ContainerTypeResponse.model_validate(container_type).model_dump())


@router.put("/{container_type_id}", response_model=StandardResponse)
def update_container_type(
    container_type_id: UUID,
    type_in: ContainerTypeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    updated = container_type_service.update_container_type(db, container_type_id, type_in)
    return StandardResponse(success=True, message="Container type updated successfully", data=ContainerTypeResponse.model_validate(updated).model_dump())