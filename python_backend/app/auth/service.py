from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from datetime import datetime, timezone
from app.auth.repository import get_user_by_email
from app.core.security import verify_password, create_access_token
from app.auth.schemas import Token
from app.core.audit import log_audit_event

def authenticate_user(db: Session, email: str, password: str, client_ip: str = "Unknown") -> Token:
    user = get_user_by_email(db, email)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not verify_password(password, user.password_hash):
        log_audit_event(
            db=db, tenant_id=user.tenant_id, user_id=user.user_id,
            module_name="Auth", action="LOGIN_FAILED", entity_name="User", entity_id=user.user_id, ip_address=client_ip
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.user_status or user.user_status.upper() != "ACTIVE":
        log_audit_event(
            db=db, tenant_id=user.tenant_id, user_id=user.user_id,
            module_name="Auth", action="LOGIN_DENIED_INACTIVE", entity_name="User", entity_id=user.user_id, ip_address=client_ip
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Inactive user account",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # --- E0-S1 Security Policies ---
    if user.tenant_id:
        from app.models.tenant import Tenant
        from app.models.user_session import UserSession
        import ipaddress
        from datetime import timedelta
        import uuid

        tenant = db.query(Tenant).filter(Tenant.tenant_id == user.tenant_id).first()
        if tenant and tenant.security_policy:
            policy = tenant.security_policy
            
            # 1. IP Allowlist
            ip_allowlist_raw = policy.get("ip_allowlist", "")
            if ip_allowlist_raw.strip():
                allowed = False
                try:
                    client_ip_obj = ipaddress.ip_address(client_ip)
                    for cidr in ip_allowlist_raw.splitlines():
                        cidr = cidr.strip()
                        if not cidr:
                            continue
                        try:
                            if client_ip_obj in ipaddress.ip_network(cidr, strict=False):
                                allowed = True
                                break
                        except ValueError:
                            pass # invalid cidr in config, ignore
                except ValueError:
                    pass # invalid client ip

                if not allowed:
                    log_audit_event(
                        db=db, tenant_id=user.tenant_id, user_id=user.user_id,
                        module_name="Auth", action="LOGIN_DENIED_IP", entity_name="User", entity_id=user.user_id, ip_address=client_ip
                    )
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN, 
                        detail="Access denied by network policy",
                        headers={"WWW-Authenticate": "Bearer"},
                    )

            # 2. MFA (Placeholder warning)
            if policy.get("mfa_enforced"):
                log_audit_event(
                    db=db, tenant_id=user.tenant_id, user_id=user.user_id,
                    module_name="Auth", action="MFA_CHALLENGE_REQUIRED", entity_name="User", entity_id=user.user_id, ip_address=client_ip
                )
                # We would normally return 401 or a special status here to trigger MFA frontend flow.
                # Since MVP step 1 focuses on building the engine, we just log it for now to allow login.
            
            # 3. Max Sessions
            try:
                max_sessions = int(policy.get("max_sessions", 3))
            except (ValueError, TypeError):
                max_sessions = 3
                
            active_sessions = db.query(UserSession).filter(UserSession.user_id == user.user_id).order_by(UserSession.created_at.asc()).all()
            
            # If we are AT the limit, we need to delete the oldest session so this new one can take its place.
            # If we are OVER the limit (e.g. limit lowered), delete enough oldest sessions.
            if len(active_sessions) >= max_sessions:
                num_to_delete = (len(active_sessions) - max_sessions) + 1
                for i in range(num_to_delete):
                    db.delete(active_sessions[i])

    # Create new session
    from app.models.user_session import UserSession
    from datetime import timedelta
    import uuid
    
    session_id = uuid.uuid4()
    new_session = UserSession(
        session_id=session_id,
        user_id=user.user_id,
        tenant_id=user.tenant_id,
        ip_address=client_ip,
        device_info="Unknown Device",
        expires_at=datetime.now(timezone.utc) + timedelta(hours=12) # Matches JWT expiry roughly
    )
    db.add(new_session)

    # Note: passing session_id to create_access_token
    access_token = create_access_token(
        subject=user.user_id,
        tenant_id=user.tenant_id,
        organization_id=user.organization_id,
        session_id=str(session_id)
    )
    
    log_audit_event(
        db=db, tenant_id=user.tenant_id, user_id=user.user_id,
        module_name="Auth", action="LOGIN_SUCCESS", entity_name="User", entity_id=user.user_id, ip_address=client_ip
    )
    
    user.last_login = datetime.now(timezone.utc)
    db.commit()
    
    return Token(access_token=access_token, token_type="bearer")
