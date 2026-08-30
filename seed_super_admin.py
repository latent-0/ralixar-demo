import asyncio
import os
from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.db.database import engine
from app.db.base import Base
from app.models.tenant import Tenant
from app.models.organization import Organization
from app.models.user import User
from app.models.role import Role, UserRole
from app.core.security import get_password_hash

def seed_super_admin():
    db = SessionLocal()
    try:
        # Bypass Row-Level Security (RLS) for the seeder script
        from sqlalchemy import text
        db.execute(text("SELECT set_config('app.bypass_rls', 'on', false)"))
        
        print("Starting Platform Super Admin Seeder...")

        # Optional Cleanup: Remove the old dummy system tenant if it exists, 
        # because Platform Super Admins do not belong to a tenant.
        sys_tenant = db.query(Tenant).filter(Tenant.tenant_code == "RALIXAR_SYSTEM").first()
        if sys_tenant:
            print("Cleaning up legacy RALIXAR_SYSTEM dummy tenant...")
            db.delete(sys_tenant)
            db.commit()

        # 1. Create Global Platform Super Admin Role (tenant_id = None)
        admin_role = db.query(Role).filter(Role.role_name == "Super Admin").first()
        if not admin_role:
            print("Creating Global Super Admin Role...")
            admin_role = Role(
                tenant_id=None,
                role_name="Super Admin",
                description="Platform Super Administrator (OPS) with all global privileges.",
                entitlements=["*"] # Star means all privileges
            )
            db.add(admin_role)
            db.commit()
            db.refresh(admin_role)

        # 2. Create Global Super Admin User (tenant_id = None, org_id = None)
        admin_email = "admin@ralixar.com"
        admin_user = db.query(User).filter(User.email == admin_email).first()
        if not admin_user:
            print(f"Creating Global Platform Admin User: {admin_email}...")
            admin_user = User(
                tenant_id=None,
                organization_id=None,
                first_name="Platform",
                last_name="Admin",
                email=admin_email,
                password_hash=get_password_hash("Admin@123"), # Default password, should be changed on first login
                user_status="ACTIVE"
            )
            db.add(admin_user)
            db.commit()
            db.refresh(admin_user)

            # 3. Assign Role to Super Admin
            user_role = UserRole(
                user_id=admin_user.user_id,
                role_id=admin_role.role_id,
                assigned_by=admin_user.user_id # Self-assigned for the bootstrap user
            )
            db.add(user_role)
            db.commit()
            print("Global Platform Admin user created successfully!")
        else:
            # If the user already existed, update them to clear their tenant_id in case they were bound
            if admin_user.tenant_id is not None or admin_user.organization_id is not None:
                print("Updating existing Super Admin to remove tenant/org bindings...")
                admin_user.tenant_id = None
                admin_user.organization_id = None
                db.commit()
            print("Super Admin user is ready.")

    except Exception as e:
        print(f"Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_super_admin()
