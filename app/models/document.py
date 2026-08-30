import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Float, Boolean, Text, JSON, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.base import Base

class Document(Base):
    __tablename__ = "documents"

    document_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.organization_id", ondelete="CASCADE"), nullable=False, index=True)
    shipment_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    document_number = Column(String(100), nullable=True)
    document_type_id = Column(String(50), nullable=True)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=False)
    mime_type = Column(String(100), nullable=False)
    content_hash = Column(String(64), nullable=False, index=True)
    intake_channel = Column(String(50), nullable=False, default="PORTAL_UPLOAD")
    quarantine_status = Column(String(50), nullable=False, default="PENDING")
    virus_scan_result = Column(String(255), nullable=True)
    is_duplicate = Column(Boolean, nullable=False, default=False)
    original_document_id = Column(UUID(as_uuid=True), ForeignKey("documents.document_id", ondelete="SET NULL"), nullable=True)
    processing_status = Column(String(50), nullable=False, default="RECEIVED")
    uploaded_by = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True, index=True)
    ocr_data = Column(JSON, nullable=True)
    extracted_data = Column(JSON, nullable=True)
    validation_data = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    tenant = relationship("Tenant")
    organization = relationship("Organization")
    uploader = relationship("User", foreign_keys=[uploaded_by])
    pages = relationship("DocumentPage", back_populates="document", cascade="all, delete-orphan")
    extractions = relationship("DocumentExtraction", back_populates="document", cascade="all, delete-orphan")
    validations = relationship("DocumentValidation", foreign_keys="[DocumentValidation.document_id]", back_populates="document", cascade="all, delete-orphan")
    jobs = relationship("DocumentProcessingJob", back_populates="document", cascade="all, delete-orphan")
    versions = relationship("DocumentVersion", back_populates="document", cascade="all, delete-orphan")


class DocumentPage(Base):
    __tablename__ = "document_pages"

    page_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.document_id", ondelete="CASCADE"), nullable=False, index=True)
    page_number = Column(Integer, nullable=False)
    image_path = Column(String(500), nullable=True)
    ocr_status = Column(String(50), nullable=False, default="PENDING")
    ocr_raw_text = Column(Text, nullable=True)
    bounding_box_data = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    document = relationship("Document", back_populates="pages")
    extractions = relationship("DocumentExtraction", back_populates="page")


class DocumentExtraction(Base):
    __tablename__ = "document_extractions"

    extraction_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.document_id", ondelete="CASCADE"), nullable=False, index=True)
    page_id = Column(UUID(as_uuid=True), ForeignKey("document_pages.page_id", ondelete="SET NULL"), nullable=True, index=True)
    field_category = Column(String(50), nullable=False, default="HEADER")
    line_item_index = Column(Integer, nullable=True)
    extracted_field = Column(String(100), nullable=False, index=True)
    extracted_value = Column(Text, nullable=True)
    corrected_value = Column(Text, nullable=True)
    confidence_score = Column(Float, nullable=False, default=0.0)
    bounding_box = Column(JSON, nullable=True)
    extracted_by = Column(String(100), nullable=False, default="CLAUDE_VISION")
    verified_status = Column(String(50), nullable=False, default="UNVERIFIED")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    document = relationship("Document", back_populates="extractions")
    page = relationship("DocumentPage", back_populates="extractions")


class DocumentValidation(Base):
    __tablename__ = "document_validations"

    validation_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.document_id", ondelete="CASCADE"), nullable=False, index=True)
    target_document_id = Column(UUID(as_uuid=True), ForeignKey("documents.document_id", ondelete="SET NULL"), nullable=True)
    validation_rule = Column(String(100), nullable=False)
    severity = Column(String(50), nullable=False, default="WARNING")
    validation_result = Column(String(50), nullable=False, default="PASSED")
    remarks = Column(Text, nullable=True)
    validated_by = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    validated_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    document = relationship("Document", foreign_keys=[document_id], back_populates="validations")
    target_document = relationship("Document", foreign_keys=[target_document_id])
    validator = relationship("User")


class DocumentProcessingJob(Base):
    __tablename__ = "document_processing_jobs"

    job_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.document_id", ondelete="CASCADE"), nullable=False, index=True)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False, index=True)
    workflow_name = Column(String(100), nullable=False)
    processing_stage = Column(String(50), nullable=False)
    processing_status = Column(String(50), nullable=False, default="QUEUED")
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    document = relationship("Document", back_populates="jobs")
    tenant = relationship("Tenant")


class DocumentVersion(Base):
    __tablename__ = "document_versions"

    version_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.document_id", ondelete="CASCADE"), nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    storage_path = Column(String(500), nullable=False)
    change_summary = Column(Text, nullable=True)
    modified_by = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    modified_date = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    document = relationship("Document", back_populates="versions")
    modifier = relationship("User")
