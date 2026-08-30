"""enforce rls on sanctions and documents

Revision ID: 9a1b2c3d4e5f
Revises: 824e1149cdd6
Create Date: 2026-08-14 20:08:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '9a1b2c3d4e5f'
down_revision: Union[str, Sequence[str], None] = '824e1149cdd6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Tables with direct tenant_id column across Epic 2 (Documents) and Epic 4 (Sanctions)
DIRECT_TENANT_TABLES = [
    # Epic 4: Sanctions Screening Domain
    'tenant_screening_configs',
    'screening_records',
    'screening_cases',
    'screening_dispositions',
    'suppression_rules',
    'entity_ownerships',
    'country_embargo_rules',
    'end_use_questionnaires',
    # Epic 2: Document Intake & OCR Pipeline
    'documents',
    'document_processing_jobs',
]

# Child document tables referencing documents.document_id
CHILD_DOCUMENT_TABLES = [
    'document_pages',
    'document_extractions',
    'document_validations',
    'document_versions',
]


def upgrade() -> None:
    # 1. Direct tenant_id tables (Epic 2 & Epic 4)
    for table in DIRECT_TENANT_TABLES:
        op.execute(f"""
            DO $$
            BEGIN
                IF EXISTS (SELECT FROM information_schema.tables WHERE table_schema = 'public' AND table_name = '{table}') THEN
                    EXECUTE 'ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;';
                    EXECUTE 'ALTER TABLE {table} FORCE ROW LEVEL SECURITY;';
                    EXECUTE 'DROP POLICY IF EXISTS tenant_isolation_policy ON {table};';
                    EXECUTE 'CREATE POLICY tenant_isolation_policy ON {table}
                        AS PERMISSIVE FOR ALL
                        USING (
                            current_setting(''app.bypass_rls'', true) = ''on''
                            OR tenant_id = nullif(current_setting(''app.current_tenant_id'', true), '''')::uuid
                        )
                        WITH CHECK (
                            current_setting(''app.bypass_rls'', true) = ''on''
                            OR tenant_id = nullif(current_setting(''app.current_tenant_id'', true), '''')::uuid
                        );';
                END IF;
            END $$;
        """)

    # 2. Child document tables (Epic 2)
    for table in CHILD_DOCUMENT_TABLES:
        op.execute(f"""
            DO $$
            BEGIN
                IF EXISTS (SELECT FROM information_schema.tables WHERE table_schema = 'public' AND table_name = '{table}') THEN
                    EXECUTE 'ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;';
                    EXECUTE 'ALTER TABLE {table} FORCE ROW LEVEL SECURITY;';
                    EXECUTE 'DROP POLICY IF EXISTS tenant_isolation_policy ON {table};';
                    EXECUTE 'CREATE POLICY tenant_isolation_policy ON {table}
                        AS PERMISSIVE FOR ALL
                        USING (
                            current_setting(''app.bypass_rls'', true) = ''on''
                            OR document_id IN (
                                SELECT document_id FROM documents
                                WHERE tenant_id = nullif(current_setting(''app.current_tenant_id'', true), '''')::uuid
                            )
                        )
                        WITH CHECK (
                            current_setting(''app.bypass_rls'', true) = ''on''
                            OR document_id IN (
                                SELECT document_id FROM documents
                                WHERE tenant_id = nullif(current_setting(''app.current_tenant_id'', true), '''')::uuid
                            )
                        );';
                END IF;
            END $$;
        """)


def downgrade() -> None:
    all_tables = DIRECT_TENANT_TABLES + CHILD_DOCUMENT_TABLES
    for table in all_tables:
        op.execute(f"""
            DO $$
            BEGIN
                IF EXISTS (SELECT FROM information_schema.tables WHERE table_schema = 'public' AND table_name = '{table}') THEN
                    EXECUTE 'DROP POLICY IF EXISTS tenant_isolation_policy ON {table};';
                    EXECUTE 'ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY;';
                    EXECUTE 'ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;';
                END IF;
            END $$;
        """)
