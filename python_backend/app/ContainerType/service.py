from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from app.ContainerType import repository as container_type_repo
from app.ContainerType.schemas import ContainerTypeCreate, ContainerTypeUpdate, ContainerNumberValidateResponse
from app.models.ContainerTypeMaster import ContainerTypeMaster

# ISO 6346 letter values - note 11, 22, 33 are deliberately skipped
_LETTER_VALUES = {
    'A': 10, 'B': 12, 'C': 13, 'D': 14, 'E': 15, 'F': 16, 'G': 17, 'H': 18,
    'I': 19, 'J': 20, 'K': 21, 'L': 23, 'M': 24, 'N': 25, 'O': 26, 'P': 27,
    'Q': 28, 'R': 29, 'S': 30, 'T': 31, 'U': 32, 'V': 34, 'W': 35, 'X': 36,
    'Y': 37, 'Z': 38,
}


def create_container_type(db: Session, type_in: ContainerTypeCreate) -> ContainerTypeMaster:
    existing = container_type_repo.get_by_iso_code(db, iso_size_type_code=type_in.iso_size_type_code)
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This ISO size/type code already exists.")
    data = type_in.model_dump()
    data["status"] = "ACTIVE"
    return container_type_repo.create_container_type(db, data)


def get_container_type(db: Session, container_type_id: UUID) -> ContainerTypeMaster:
    container_type = container_type_repo.get_container_type(db, container_type_id)
    if not container_type:
        raise HTTPException(status_code=404, detail="Container type not found")
    return container_type


def get_container_types(db: Session, skip: int = 0, limit: int = 100) -> list[ContainerTypeMaster]:
    return container_type_repo.get_container_types(db, skip=skip, limit=limit)


def update_container_type(db: Session, container_type_id: UUID, type_in: ContainerTypeUpdate) -> ContainerTypeMaster:
    container_type = get_container_type(db, container_type_id)
    update_data = type_in.model_dump(exclude_unset=True)
    return container_type_repo.update_container_type(db, container_type, update_data)


def validate_container_number(container_number: str) -> ContainerNumberValidateResponse:
    # AC3 - ISO 6346 check-digit validation, used by gate OCR (R-1403)
    normalized = container_number.strip().upper().replace(" ", "")

    if len(normalized) != 11:
        return ContainerNumberValidateResponse(
            container_number=container_number,
            is_valid=False,
            expected_check_digit=-1,
            provided_check_digit=None,
            detail=f"Container number must be exactly 11 characters, got {len(normalized)}."
        )

    owner_and_category = normalized[:4]
    serial = normalized[4:10]
    provided_check_digit_char = normalized[10]

    if not owner_and_category.isalpha():
        return ContainerNumberValidateResponse(
            container_number=container_number, is_valid=False, expected_check_digit=-1,
            provided_check_digit=None, detail="First 4 characters must be letters (owner code + category identifier)."
        )
    if not serial.isdigit():
        return ContainerNumberValidateResponse(
            container_number=container_number, is_valid=False, expected_check_digit=-1,
            provided_check_digit=None, detail="Characters 5-10 must be digits (serial number)."
        )
    if not provided_check_digit_char.isdigit():
        return ContainerNumberValidateResponse(
            container_number=container_number, is_valid=False, expected_check_digit=-1,
            provided_check_digit=None, detail="Character 11 must be a digit (check digit)."
        )

    chars = owner_and_category + serial
    total = 0
    for i, ch in enumerate(chars):
        value = _LETTER_VALUES[ch] if ch.isalpha() else int(ch)
        total += value * (2 ** i)

    remainder = total % 11
    expected_check_digit = 0 if remainder == 10 else remainder
    provided_check_digit = int(provided_check_digit_char)

    is_valid = expected_check_digit == provided_check_digit
    return ContainerNumberValidateResponse(
        container_number=container_number,
        is_valid=is_valid,
        expected_check_digit=expected_check_digit,
        provided_check_digit=provided_check_digit,
        detail="Check digit is valid." if is_valid else "Check digit mismatch - possible OCR misread.",
    )