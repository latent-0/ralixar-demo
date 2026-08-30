from sqlalchemy.orm import Session
from uuid import UUID
from typing import Optional
from app.models.audit_log import AuditLog

def log_audit_event(
    db: Session,
    tenant_id: UUID,
    user_id: Optional[UUID],
    module_name: str,
    action: str,
    entity_name: str,
    entity_id: UUID,
    ip_address: Optional[str] = None
) -> None:
    """
    Writes a secure, immutable event to the audit trail.
    """
    audit_entry = AuditLog(
        tenant_id=tenant_id,
        user_id=user_id,
        module_name=module_name,
        action=action,
        entity_name=entity_name,
        entity_id=entity_id,
        ip_address=ip_address
    )
    db.add(audit_entry)
    db.commit()
