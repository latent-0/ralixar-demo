from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import uuid4
from app.api.dependencies import get_db, get_current_user
from app.models.user import User
from app.events.producer import usage_producer
from app.events.schemas import UsageEvent

router = APIRouter()

@router.post("/process-document")
async def process_document_mock(
    document_type: str = "INVOICE",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Mock endpoint to simulate a user processing a customs document.
    This triggers a billable 'DOCUMENT_PROCESSED' Kafka event.
    """
    # ... In a real app, core EXIM logic would process the document here ...
    
    # 1. Generate a deterministic idempotency key for this specific action
    # (In reality, this might be tied to the document ID or transaction ID)
    transaction_id = str(uuid4())
    idem_key = f"doc_proc_{current_user.tenant_id}_{transaction_id}"
    
    # 2. Construct the rigidly-typed Kafka Usage Event
    event = UsageEvent(
        tenant_id=current_user.tenant_id,
        organization_id=current_user.organization_id,
        meter_name="DOCUMENT_PROCESSED",
        quantity=1.0,
        unit="document",
        idempotency_key=idem_key,
        correlation_id=transaction_id,
        metadata={"document_type": document_type, "processed_by": str(current_user.user_id)}
    )
    
    # 3. Fire and forget to Kafka (Conveyor Belt)
    await usage_producer.emit_usage_event(event)
    
    return {
        "status": "Success",
        "message": f"{document_type} processed.",
        "usage_event_emitted": idem_key
    }
