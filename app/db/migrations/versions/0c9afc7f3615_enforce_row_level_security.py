"""enforce row level security

Revision ID: 0c9afc7f3615
Revises: df9efcd6e734
Create Date: 2026-08-08 14:09:09.893305

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0c9afc7f3615'
down_revision: Union[str, Sequence[str], None] = 'df9efcd6e734'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    tables = ['organizations', 'roles', 'users', 'audit_logs']
    for table in tables:
        # Enable RLS
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;")
        # Since we are using the 'postgres' superuser, we MUST force RLS to apply it
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY;")
        
        # Create policy allowing access if tenant_id matches the session variable
        # OR if bypass_rls is explicitly set to 'on' for system tasks
        op.execute(f"""
            CREATE POLICY tenant_isolation_policy ON {table}
            AS PERMISSIVE FOR ALL
            USING (
                current_setting('app.bypass_rls', true) = 'on'
                OR tenant_id = nullif(current_setting('app.current_tenant_id', true), '')::uuid
            )
            WITH CHECK (
                current_setting('app.bypass_rls', true) = 'on'
                OR tenant_id = nullif(current_setting('app.current_tenant_id', true), '')::uuid
            );
        """)

def downgrade() -> None:
    tables = ['organizations', 'roles', 'users', 'audit_logs']
    for table in tables:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_policy ON {table};")
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;")
