from typing import Generator, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.db.session import SessionLocal
from app.config import settings
from app.models.user import User
from pydantic import BaseModel, ValidationError
from app.roles import service as role_service

reusable_oauth2 = OAuth2PasswordBearer(
    tokenUrl="/auth/login"
)

class TokenPayload(BaseModel):
    sub: Optional[str] = None
    session_id: Optional[str] = None

def get_db() -> Generator:
    try:
        db = SessionLocal()
        yield db
    finally:
        db.close()

def get_current_user(
    db: Session = Depends(get_db), token: str = Depends(reusable_oauth2)
) -> User:
    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
        )
        token_data = TokenPayload(**payload)
    except (JWTError, ValidationError):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Could not validate credentials",
        )
    user = db.query(User).filter(User.user_id == token_data.sub).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.user_status != "ACTIVE":
        raise HTTPException(status_code=400, detail="Inactive user")
        
    if token_data.session_id:
        from app.models.user_session import UserSession
        session_exists = db.query(UserSession).filter(UserSession.session_id == token_data.session_id).first()
        if not session_exists:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session has been revoked or expired"
            )
        
    # Enforce RLS isolation: Inject the tenant context into the PostgreSQL connection safely
    if user.tenant_id:
        db.execute(text("SELECT set_config('app.bypass_rls', 'off', false)"))
        db.execute(text("SELECT set_config('app.current_tenant_id', :tenant_id, false)"), {"tenant_id": str(user.tenant_id)})
    else:
        # Global platform users (Super Admin) bypass RLS
        db.execute(text("SELECT set_config('app.bypass_rls', 'on', false)"))
    
    return user

class RequireEntitlement:
    def __init__(self, entitlement: str):
        self.entitlement = entitlement

    def __call__(self, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
        # For simplicity, super admins might bypass this, but for MVP we strictly check
        user_entitlements = role_service.get_user_entitlements(db, current_user.user_id)
        if self.entitlement not in user_entitlements:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required entitlement: {self.entitlement}"
            )
        return current_user
