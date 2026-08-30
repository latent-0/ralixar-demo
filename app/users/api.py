from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from app.api.dependencies import get_db, get_current_user
from app.users import service as user_service
from app.users.schemas import UserCreate, UserUpdate, UserResponse, ChangePasswordRequest
from app.auth.schemas import StandardResponse
from app.models.user import User
from app.core.security import verify_password, get_password_hash
from fastapi import HTTPException, status

router = APIRouter()

@router.post("/me/change-password", response_model=StandardResponse)
def change_password(
    request: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not verify_password(request.old_password, current_user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Incorrect old password")
        
    current_user.password_hash = get_password_hash(request.new_password)
    current_user.must_change_password = False
    db.commit()
    
    return StandardResponse(
        success=True,
        message="Password changed successfully"
    )

@router.post("", response_model=StandardResponse)
def create_user(
    user_in: UserCreate, 
    db: Session = Depends(get_db)
):
    # Note: Usually creating a user is restricted to an admin.
    # For now, we allow creation directly for testing.
    user = user_service.create_user(db, user_in)
    return StandardResponse(
        success=True,
        message="User created successfully",
        data=UserResponse.model_validate(user).model_dump()
    )

@router.get("", response_model=StandardResponse)
def list_users(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Filter users by the current user's tenant
    users = user_service.get_users(db, tenant_id=current_user.tenant_id, skip=skip, limit=limit)
    return StandardResponse(
        success=True,
        message="Users fetched successfully",
        data=[UserResponse.model_validate(u).model_dump() for u in users]
    )

@router.get("/{user_id}", response_model=StandardResponse)
def get_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    user = user_service.get_user(db, user_id)
    # Ensure they are in the same tenant
    if user.tenant_id != current_user.tenant_id:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Not authorized to access this user")
        
    return StandardResponse(
        success=True,
        message="User fetched successfully",
        data=UserResponse.model_validate(user).model_dump()
    )

@router.put("/{user_id}", response_model=StandardResponse)
def update_user(
    user_id: UUID,
    user_in: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Check access rights first
    user = user_service.get_user(db, user_id)
    if user.tenant_id != current_user.tenant_id:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Not authorized to update this user")
        
    updated_user = user_service.update_user(db, user_id, user_in)
    return StandardResponse(
        success=True,
        message="User updated successfully",
        data=UserResponse.model_validate(updated_user).model_dump()
    )
