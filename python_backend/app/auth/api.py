from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.api.dependencies import get_db, get_current_user, reusable_oauth2
from app.auth.service import authenticate_user
from app.auth.schemas import StandardResponse, LoginRequest
from app.models.user import User

router = APIRouter()

@router.post("/login")
def login(request: Request, db: Session = Depends(get_db), form_data: OAuth2PasswordRequestForm = Depends()):
    # We use OAuth2PasswordRequestForm which expects 'username' and 'password'
    # We treat 'username' as the email
    client_ip = request.client.host if request.client else "Unknown"
    token = authenticate_user(db, email=form_data.username, password=form_data.password, client_ip=client_ip)
    # The response here follows the OAuth2 spec (access_token, token_type)
    # If the architecture requires StandardResponse, we typically wrap it, but Swagger UI expects the exact OAuth2 structure for its native authorize button.
    # So we return the token directly for the /login endpoint.
    return token

@router.post("/login/json", response_model=StandardResponse)
def login_json(request_data: LoginRequest, request: Request, db: Session = Depends(get_db)):
    # This endpoint accepts standard JSON payload for React/React Native frontends
    client_ip = request.client.host if request.client else "Unknown"
    token = authenticate_user(db, email=request_data.email, password=request_data.password, client_ip=client_ip)
    return StandardResponse(
        success=True,
        message="Login successful",
        data={
            "access_token": token.access_token,
            "token_type": token.token_type
        }
    )

@router.get("/me", response_model=StandardResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return StandardResponse(
        success=True,
        message="User fetched successfully",
        data={
            "user_id": str(current_user.user_id),
            "email": current_user.email,
            "first_name": current_user.first_name,
            "last_name": current_user.last_name,
            "tenant_id": str(current_user.tenant_id) if current_user.tenant_id else None,
            "must_change_password": current_user.must_change_password,
            "roles": [{"role_name": ur.role.role_name} for ur in current_user.roles] if getattr(current_user, 'roles', None) else []
        }
    )

@router.post("/logout", response_model=StandardResponse)
def logout(db: Session = Depends(get_db), current_user: User = Depends(get_current_user), token: str = Depends(reusable_oauth2)):
    from app.config import settings
    from jose import jwt
    from app.models.user_session import UserSession
    
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        session_id = payload.get("session_id")
        if session_id:
            db.query(UserSession).filter(UserSession.session_id == session_id).delete()
            db.commit()
    except Exception:
        pass # Ignore decode errors on logout, just proceed
        
    return StandardResponse(success=True, message="Logged out successfully")
