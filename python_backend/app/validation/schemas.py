from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field, UUID4


class ValidationRuleResultSchema(BaseModel):
    rule_name: str
    rule_category: str
    severity: str
    status: str
    remarks: str
    remediation_action: Optional[str] = None


class ValidationScorecardResponse(BaseModel):
    document_id: str
    overall_status: str
    total_rules_checked: int
    blocking_errors: int
    warnings: int
    results: List[ValidationRuleResultSchema]


class DocumentValidationItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    validation_id: UUID4
    document_id: UUID4
    validation_rule: str
    severity: str
    validation_result: str
    remarks: Optional[str] = None
    validated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
