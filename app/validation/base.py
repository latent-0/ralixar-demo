from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.models.document import Document, DocumentExtraction


class ValidationRuleResult(BaseModel):
    rule_name: str
    rule_category: str
    severity: str = "WARNING"  # BLOCKING, WARNING, INFO
    status: str = "PASSED"  # PASSED, FAILED, WARNING
    remarks: str
    remediation_action: Optional[str] = None


class ValidationScorecard(BaseModel):
    document_id: str
    overall_status: str  # PASSED, FAILED, REQUIRES_REVIEW
    total_rules_checked: int
    blocking_errors: int
    warnings: int
    results: List[ValidationRuleResult]


class AbstractValidationRule(ABC):
    @abstractmethod
    def validate(
        self, db: Session, document: Document, extractions: List[DocumentExtraction]
    ) -> List[ValidationRuleResult]:
        """Run validation logic on document extractions and return rule results."""
        pass
