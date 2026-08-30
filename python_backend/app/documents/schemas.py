from enum import Enum
from typing import Optional, List, Any, Dict
from datetime import datetime
from pydantic import BaseModel, UUID4, Field, ConfigDict

class IntakeChannel(str, Enum):
    PORTAL_UPLOAD = "PORTAL_UPLOAD"
    EMAIL_IN = "EMAIL_IN"
    MOBILE_PHOTO = "MOBILE_PHOTO"
    SFTP = "SFTP"
    EDI_AS2 = "EDI_AS2"

class QuarantineStatus(str, Enum):
    PENDING = "PENDING"
    CLEAN = "CLEAN"
    QUARANTINED = "QUARANTINED"

class ProcessingStatus(str, Enum):
    RECEIVED = "RECEIVED"
    PROCESSING = "PROCESSING"
    EXTRACTED = "EXTRACTED"
    PENDING_REVIEW = "PENDING_REVIEW"
    VERIFIED = "VERIFIED"
    FAILED = "FAILED"

class FieldCategory(str, Enum):
    HEADER = "HEADER"
    LINE_ITEM = "LINE_ITEM"

class VerifiedStatus(str, Enum):
    UNVERIFIED = "UNVERIFIED"
    AUTO_VERIFIED = "AUTO_VERIFIED"
    HUMAN_VERIFIED = "HUMAN_VERIFIED"
    REJECTED = "REJECTED"

class ValidationSeverity(str, Enum):
    BLOCKING = "BLOCKING"
    WARNING = "WARNING"

class ValidationResult(str, Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    WARNING = "WARNING"

# --- Document Page Schemas ---
class DocumentPageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    page_id: UUID4
    document_id: UUID4
    page_number: int
    image_path: Optional[str] = None
    ocr_status: str
    ocr_raw_text: Optional[str] = None
    bounding_box_data: Optional[Dict[str, Any]] = None
    created_at: datetime

# --- Document Extraction Schemas ---
class DocumentExtractionCreate(BaseModel):
    field_category: FieldCategory = FieldCategory.HEADER
    line_item_index: Optional[int] = None
    extracted_field: str
    extracted_value: Optional[str] = None
    confidence_score: float = 0.0
    bounding_box: Optional[Dict[str, Any]] = None
    extracted_by: str = "CLAUDE_VISION"
    page_id: Optional[UUID4] = None

class DocumentExtractionUpdate(BaseModel):
    corrected_value: str
    verified_status: VerifiedStatus = VerifiedStatus.HUMAN_VERIFIED

class DocumentExtractionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    extraction_id: UUID4
    document_id: UUID4
    page_id: Optional[UUID4] = None
    field_category: str
    line_item_index: Optional[int] = None
    extracted_field: str
    extracted_value: Optional[str] = None
    corrected_value: Optional[str] = None
    confidence_score: float
    bounding_box: Optional[Dict[str, Any]] = None
    extracted_by: str
    verified_status: str
    created_at: datetime
    updated_at: datetime

# --- Document Validation Schemas ---
class DocumentValidationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    validation_id: UUID4
    document_id: UUID4
    target_document_id: Optional[UUID4] = None
    validation_rule: str
    severity: str
    validation_result: str
    remarks: Optional[str] = None
    validated_by: Optional[UUID4] = None
    validated_at: datetime

# --- Document Processing Job Schemas ---
class DocumentProcessingJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    job_id: UUID4
    document_id: UUID4
    tenant_id: UUID4
    workflow_name: str
    processing_stage: str
    processing_status: str
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime

# --- Document Version Schemas ---
class DocumentVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    version_id: UUID4
    document_id: UUID4
    version_number: int
    storage_path: str
    change_summary: Optional[str] = None
    modified_by: Optional[UUID4] = None
    modified_date: datetime

# --- Main Document Schemas ---
class DocumentBase(BaseModel):
    document_number: Optional[str] = None
    document_type_id: Optional[str] = None
    shipment_id: Optional[UUID4] = None

class DocumentResponse(DocumentBase):
    model_config = ConfigDict(from_attributes=True)

    document_id: UUID4
    tenant_id: UUID4
    organization_id: UUID4
    file_name: str
    file_path: str
    file_size: int
    mime_type: str
    content_hash: str
    intake_channel: str
    quarantine_status: str
    virus_scan_result: Optional[str] = None
    is_duplicate: bool
    original_document_id: Optional[UUID4] = None
    processing_status: str
    uploaded_by: Optional[UUID4] = None
    ocr_data: Optional[Dict[str, Any]] = None
    extracted_data: Optional[Dict[str, Any]] = None
    validation_data: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime
