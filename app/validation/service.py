import uuid
from typing import List
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.models.document import DocumentValidation
from app.models.user import User
from app.validation.base import ValidationScorecard
from app.validation.repository import ValidationRepository
from app.validation.rules.cross_document import CrossDocumentValidator
from app.validation.rules.customs_compliance import CustomsComplianceValidator
from app.validation.rules.math_integrity import MathIntegrityValidator


class ValidationService:
    @staticmethod
    def validate_document(
        db: Session, document_id: uuid.UUID, current_user: User
    ) -> ValidationScorecard:
        document = ValidationRepository.get_document_by_id(db, document_id, current_user.tenant_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")

        extractions = document.extractions
        if not extractions:
            raise HTTPException(
                status_code=400,
                detail="No extractions found for document. Please run extraction step first.",
            )

        # 1. Clear old validation records
        ValidationRepository.clear_document_validations(db, document.document_id)

        # 2. Run Validation Rules
        all_results = []
        all_results.extend(MathIntegrityValidator().validate(db=db, document=document, extractions=extractions))
        all_results.extend(CustomsComplianceValidator().validate(db=db, document=document, extractions=extractions))
        all_results.extend(CrossDocumentValidator().validate(db=db, document=document, extractions=extractions))

        # 3. Calculate Scorecard Metrics
        blocking_errors = 0
        warnings = 0
        for r in all_results:
            if r.status in ("FAILED", "BLOCKED") and r.severity == "BLOCKING":
                blocking_errors += 1
            elif r.status in ("WARNING", "FAILED") and r.severity == "WARNING":
                warnings += 1

            full_remarks = r.remarks
            if r.remediation_action:
                full_remarks += f" [Remediation: {r.remediation_action}]"

            ValidationRepository.create_validation(
                db=db,
                document_id=document.document_id,
                validation_rule=r.rule_name,
                severity=r.severity,
                validation_result=r.status,
                remarks=full_remarks,
            )

        # 4. Determine Overall Scorecard Status & Update Document
        if blocking_errors > 0:
            overall_status = "FAILED"
            document.processing_status = "PENDING_REVIEW"
        elif warnings > 0:
            overall_status = "REQUIRES_REVIEW"
            document.processing_status = "PENDING_REVIEW"
        else:
            overall_status = "PASSED"
            document.processing_status = "VERIFIED"

        scorecard = ValidationScorecard(
            document_id=str(document.document_id),
            overall_status=overall_status,
            total_rules_checked=len(all_results),
            blocking_errors=blocking_errors,
            warnings=warnings,
            results=all_results,
        )

        # 5. Save Option 2 Hybrid JSONB directly on Document model
        document.validation_data = scorecard.model_dump()
        db.commit()

        # Record in immutable audit log
        from app.core.audit import log_audit_event
        log_audit_event(
            db=db,
            tenant_id=current_user.tenant_id,
            user_id=current_user.user_id,
            module_name="validation",
            action="VALIDATION_COMPLETED",
            entity_name="document",
            entity_id=document.document_id,
        )

        return scorecard

    @staticmethod
    def get_document_validations(
        db: Session, document_id: uuid.UUID, current_user: User
    ) -> List[DocumentValidation]:
        return ValidationRepository.get_validations_by_document_id(
            db, document_id, current_user.tenant_id
        )
