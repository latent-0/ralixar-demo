from datetime import datetime, timedelta, timezone
from typing import Optional, Union, Any
from jose import jwt
from app.config import settings
import bcrypt

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def get_password_hash(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def create_access_token(
    subject: Union[str, Any], 
    tenant_id: Optional[str] = None,
    organization_id: Optional[str] = None,
    session_id: Optional[str] = None,
    expires_delta: Optional[timedelta] = None
) -> str:
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode = {
        "exp": expire, 
        "sub": str(subject)
    }
    if tenant_id:
        to_encode["tenant_id"] = str(tenant_id)
    if organization_id:
        to_encode["organization_id"] = str(organization_id)
    if session_id:
        to_encode["session_id"] = str(session_id)
        
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt
