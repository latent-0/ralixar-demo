from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
import secrets
import string

from app.tenants import repository as tenant_repo
from app.tenants.schemas import TenantCreate, TenantUpdate
from app.models.tenant import Tenant
from app.models.role import Role, UserRole
from app.models.user import User
from app.core.security import get_password_hash
from app.core.email import send_welcome_email

def generate_password(length=12):
    characters = string.ascii_letters + string.digits + "!@#$%^&*"
    return "".join(secrets.choice(characters) for _ in range(length))

def create_tenant(db: Session, tenant_in: TenantCreate) -> Tenant:
    existing_tenant = tenant_repo.get_tenant_by_code(db, tenant_code=tenant_in.tenant_code)
    if existing_tenant:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tenant with this code already exists."
        )
    
    # 1. Prepare Tenant Data
    tenant_data = tenant_in.model_dump(exclude={"admin_email", "admin_first_name", "admin_last_name", "admin_mobile"})
    tenant_data["status"] = "ACTIVE"
    
    try:
        # 2. Create Tenant
        db_tenant = Tenant(**tenant_data)
        db.add(db_tenant)
        db.flush() # Get tenant_id without committing
        
        # 3. Create TA Role
        ta_role = Role(
            tenant_id=db_tenant.tenant_id,
            role_name="Tenant Administrator",
            description="Full administrative access to the tenant",
            entitlements=["tenant:*"]
        )
        db.add(ta_role)
        db.flush()
        
        # 4. Create TA User
        temp_password = generate_password()
        ta_user = User(
            tenant_id=db_tenant.tenant_id,
            organization_id=None, # TA creates organizations later
            first_name=tenant_in.admin_first_name,
            last_name=tenant_in.admin_last_name,
            email=tenant_in.admin_email,
            mobile=tenant_in.admin_mobile,
            password_hash=get_password_hash(temp_password),
            user_status="ACTIVE",
            must_change_password=True
        )
        db.add(ta_user)
        db.flush()
        
        # 5. Bind User to Role
        user_role = UserRole(
            user_id=ta_user.user_id,
            role_id=ta_role.role_id,
            assigned_by=ta_user.user_id # Self-assigned at genesis
        )
        db.add(user_role)
        
        # 6. Commit transaction
        db.commit()
        db.refresh(db_tenant)
        
        # 7. Send Welcome Email
        try:
            send_welcome_email(
                to_email=ta_user.email,
                first_name=ta_user.first_name,
                temp_password=temp_password,
                tenant_name=db_tenant.tenant_name
            )
        except Exception as e:
            # We don't fail the tenant creation if email fails
            print(f"Failed to send email to {ta_user.email}: {e}")
            
        return db_tenant

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to provision tenant: {str(e)}")

def get_tenant(db: Session, tenant_id: UUID) -> Tenant:
    tenant = tenant_repo.get_tenant(db, tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return tenant

def get_tenants(db: Session, skip: int = 0, limit: int = 100) -> list[Tenant]:
    return tenant_repo.get_tenants(db, skip, limit)

def update_tenant(db: Session, tenant_id: UUID, tenant_in: TenantUpdate) -> Tenant:
    db_tenant = get_tenant(db, tenant_id)
    update_data = tenant_in.model_dump(exclude_unset=True)
    return tenant_repo.update_tenant(db, db_tenant, update_data)
