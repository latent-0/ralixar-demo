from pydantic import BaseModel, Field
from typing import Optional, Any, Dict
from datetime import datetime, timezone
from uuid import UUID
import uuid

class UsageEvent(BaseModel):
    """
    Schema for all billable actions in the EXIM platform.
    This acts as our local schema registry contract.
    """
    event_id: UUID = Field(default_factory=uuid.uuid4)
    tenant_id: UUID = Field(..., description="The tenant being billed")
    organization_id: Optional[UUID] = Field(None, description="Optional organization for sub-billing")
    
    meter_name: str = Field(..., description="The name of the meter (e.g., DOCUMENT_PROCESSED, PREDICTION_SERVED)")
    quantity: float = Field(default=1.0, description="The billable quantity")
    unit: str = Field(default="count", description="Unit of measurement (count, bytes, seconds)")
    
    idempotency_key: str = Field(..., description="Unique key to prevent double billing if a partition is replayed")
    correlation_id: Optional[str] = Field(None, description="ID linking this event back to a specific shipment or document")
    
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Any additional context (e.g., model version used)")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

