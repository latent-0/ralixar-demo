"""add_sanctions_screening_tables

Revision ID: 824e1149cdd6
Revises: 0c9ca4c9e865
Create Date: 2026-08-13 20:49:47.888121

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '824e1149cdd6'
down_revision: Union[str, Sequence[str], None] = '0c9ca4c9e865'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. sanctions_lists
    op.create_table(
        'sanctions_lists',
        sa.Column('list_id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('list_code', sa.String(50), nullable=False, unique=True),
        sa.Column('list_name', sa.String(255), nullable=False),
        sa.Column('issuing_authority', sa.String(100), nullable=False),
        sa.Column('jurisdiction', sa.String(50), nullable=False, server_default='GLOBAL'),
        sa.Column('version', sa.String(50), nullable=False, server_default='1.0.0'),
        sa.Column('source_url', sa.String(500), nullable=True),
        sa.Column('total_entries', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('checksum', sa.String(64), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('published_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        if_not_exists=True,
    )
    op.create_index('ix_sanctions_lists_list_code', 'sanctions_lists', ['list_code'], if_not_exists=True)

    # 2. sanctions_entries
    op.create_table(
        'sanctions_entries',
        sa.Column('entry_id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('list_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('sanctions_lists.list_id', ondelete='CASCADE'), nullable=False),
        sa.Column('entity_type', sa.String(50), nullable=False, server_default='ENTITY'),
        sa.Column('primary_name', sa.String(255), nullable=False),
        sa.Column('original_script_name', sa.String(255), nullable=True),
        sa.Column('transliterated_name', sa.String(255), nullable=True),
        sa.Column('nationality', sa.String(100), nullable=True),
        sa.Column('country_code', sa.String(10), nullable=True),
        sa.Column('programs', sa.JSON(), nullable=True),
        sa.Column('identifiers', sa.JSON(), nullable=True),
        sa.Column('addresses', sa.JSON(), nullable=True),
        sa.Column('remarks', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        if_not_exists=True,
    )
    op.create_index('ix_sanctions_entries_primary_name', 'sanctions_entries', ['primary_name'], if_not_exists=True)
    op.create_index('ix_sanctions_entries_country_code', 'sanctions_entries', ['country_code'], if_not_exists=True)
    op.create_index('ix_sanctions_entries_list_id', 'sanctions_entries', ['list_id'], if_not_exists=True)

    # 3. sanctions_aliases
    op.create_table(
        'sanctions_aliases',
        sa.Column('alias_id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('entry_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('sanctions_entries.entry_id', ondelete='CASCADE'), nullable=False),
        sa.Column('alias_name', sa.String(255), nullable=False),
        sa.Column('alias_type', sa.String(50), nullable=False, server_default='A.K.A.'),
        sa.Column('original_script', sa.String(255), nullable=True),
        sa.Column('transliterated_name', sa.String(255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        if_not_exists=True,
    )
    op.create_index('ix_sanctions_aliases_alias_name', 'sanctions_aliases', ['alias_name'], if_not_exists=True)
    op.create_index('ix_sanctions_aliases_entry_id', 'sanctions_aliases', ['entry_id'], if_not_exists=True)

    # 4. tenant_screening_configs
    op.create_table(
        'tenant_screening_configs',
        sa.Column('config_id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('tenants.tenant_id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('exact_match_threshold', sa.Float(), nullable=False, server_default='1.0'),
        sa.Column('fuzzy_match_threshold', sa.Float(), nullable=False, server_default='0.85'),
        sa.Column('phonetic_match_threshold', sa.Float(), nullable=False, server_default='0.80'),
        sa.Column('token_match_threshold', sa.Float(), nullable=False, server_default='0.80'),
        sa.Column('auto_hold_threshold', sa.Float(), nullable=False, server_default='0.85'),
        sa.Column('enable_phonetic', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('enable_transliteration', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('enable_token_embeddings', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('enable_50_percent_rule', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('sla_hours_warning', sa.Integer(), nullable=False, server_default='24'),
        sa.Column('sla_hours_escalation', sa.Integer(), nullable=False, server_default='48'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        if_not_exists=True,
    )
    op.create_index('ix_tenant_screening_configs_tenant_id', 'tenant_screening_configs', ['tenant_id'], if_not_exists=True)

    # 5. screening_records
    op.create_table(
        'screening_records',
        sa.Column('screening_id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('tenants.tenant_id', ondelete='CASCADE'), nullable=False),
        sa.Column('organization_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('organizations.organization_id', ondelete='CASCADE'), nullable=False),
        sa.Column('party_name', sa.String(255), nullable=False),
        sa.Column('party_type', sa.String(50), nullable=False, server_default='COUNTERPARTY'),
        sa.Column('country_code', sa.String(10), nullable=True),
        sa.Column('tax_id', sa.String(100), nullable=True),
        sa.Column('duns_number', sa.String(50), nullable=True),
        sa.Column('shipment_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('document_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('documents.document_id', ondelete='SET NULL'), nullable=True),
        sa.Column('screening_type', sa.String(50), nullable=False, server_default='INTERACTIVE'),
        sa.Column('overall_status', sa.String(50), nullable=False, server_default='CLEAN'),
        sa.Column('hold_status', sa.String(50), nullable=False, server_default='NO_HOLD'),
        sa.Column('highest_match_score', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('match_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('matched_entity_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('sanctions_entries.entry_id', ondelete='SET NULL'), nullable=True),
        sa.Column('list_versions_snapshot', sa.JSON(), nullable=False),
        sa.Column('screened_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.user_id', ondelete='SET NULL'), nullable=True),
        sa.Column('certificate_hash', sa.String(64), nullable=False),
        sa.Column('details', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        if_not_exists=True,
    )
    op.create_index('ix_screening_records_party_name', 'screening_records', ['party_name'], if_not_exists=True)
    op.create_index('ix_screening_records_tenant_id', 'screening_records', ['tenant_id'], if_not_exists=True)
    op.create_index('ix_screening_records_certificate_hash', 'screening_records', ['certificate_hash'], if_not_exists=True)

    # 6. screening_cases
    op.create_table(
        'screening_cases',
        sa.Column('case_id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('case_number', sa.String(50), nullable=False, unique=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('tenants.tenant_id', ondelete='CASCADE'), nullable=False),
        sa.Column('screening_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('screening_records.screening_id', ondelete='CASCADE'), nullable=False),
        sa.Column('matched_entry_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('sanctions_entries.entry_id', ondelete='CASCADE'), nullable=False),
        sa.Column('matched_entity_name', sa.String(255), nullable=False),
        sa.Column('match_score', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('match_reasons', sa.JSON(), nullable=True),
        sa.Column('case_priority', sa.String(50), nullable=False, server_default='MEDIUM'),
        sa.Column('case_status', sa.String(50), nullable=False, server_default='OPEN'),
        sa.Column('sla_due_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_sla_breached', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('assigned_to', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.user_id', ondelete='SET NULL'), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        if_not_exists=True,
    )
    op.create_index('ix_screening_cases_case_number', 'screening_cases', ['case_number'], if_not_exists=True)
    op.create_index('ix_screening_cases_tenant_id', 'screening_cases', ['tenant_id'], if_not_exists=True)
    op.create_index('ix_screening_cases_screening_id', 'screening_cases', ['screening_id'], if_not_exists=True)

    # 7. screening_dispositions
    op.create_table(
        'screening_dispositions',
        sa.Column('disposition_id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('case_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('screening_cases.case_id', ondelete='CASCADE'), nullable=False),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('tenants.tenant_id', ondelete='CASCADE'), nullable=False),
        sa.Column('disposition_type', sa.String(50), nullable=False),
        sa.Column('disposition_reason', sa.Text(), nullable=False),
        sa.Column('adjudicated_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.user_id', ondelete='SET NULL'), nullable=True),
        sa.Column('adjudicated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('hold_action_taken', sa.String(50), nullable=False, server_default='MAINTAIN_HOLD'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        if_not_exists=True,
    )
    op.create_index('ix_screening_dispositions_case_id', 'screening_dispositions', ['case_id'], if_not_exists=True)
    op.create_index('ix_screening_dispositions_tenant_id', 'screening_dispositions', ['tenant_id'], if_not_exists=True)

    # 8. suppression_rules
    op.create_table(
        'suppression_rules',
        sa.Column('rule_id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('tenants.tenant_id', ondelete='CASCADE'), nullable=False),
        sa.Column('party_name_normalized', sa.String(255), nullable=False),
        sa.Column('matched_entry_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('sanctions_entries.entry_id', ondelete='CASCADE'), nullable=False),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.user_id', ondelete='SET NULL'), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        if_not_exists=True,
    )
    op.create_index('ix_suppression_rules_party_name_normalized', 'suppression_rules', ['party_name_normalized'], if_not_exists=True)
    op.create_index('ix_suppression_rules_tenant_id', 'suppression_rules', ['tenant_id'], if_not_exists=True)

    # 9. entity_ownerships
    op.create_table(
        'entity_ownerships',
        sa.Column('ownership_id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('tenants.tenant_id', ondelete='CASCADE'), nullable=False),
        sa.Column('parent_entity_name', sa.String(255), nullable=False),
        sa.Column('child_entity_name', sa.String(255), nullable=False),
        sa.Column('ownership_percentage', sa.Float(), nullable=False),
        sa.Column('is_parent_sanctioned', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('matched_entry_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('sanctions_entries.entry_id', ondelete='SET NULL'), nullable=True),
        sa.Column('source', sa.String(100), nullable=False, server_default='CORPORATE_REGISTRY'),
        sa.Column('is_verified', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        if_not_exists=True,
    )
    op.create_index('ix_entity_ownerships_parent_entity_name', 'entity_ownerships', ['parent_entity_name'], if_not_exists=True)
    op.create_index('ix_entity_ownerships_child_entity_name', 'entity_ownerships', ['child_entity_name'], if_not_exists=True)
    op.create_index('ix_entity_ownerships_tenant_id', 'entity_ownerships', ['tenant_id'], if_not_exists=True)

    # 10. country_embargo_rules
    op.create_table(
        'country_embargo_rules',
        sa.Column('rule_id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('tenants.tenant_id', ondelete='CASCADE'), nullable=False),
        sa.Column('country_code', sa.String(10), nullable=False),
        sa.Column('country_name', sa.String(100), nullable=False),
        sa.Column('embargo_type', sa.String(50), nullable=False, server_default='NONE'),
        sa.Column('risk_score', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('restricted_hs_chapters', sa.JSON(), nullable=True),
        sa.Column('requires_end_user_certificate', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        if_not_exists=True,
    )
    op.create_index('ix_country_embargo_rules_country_code', 'country_embargo_rules', ['country_code'], if_not_exists=True)
    op.create_index('ix_country_embargo_rules_tenant_id', 'country_embargo_rules', ['tenant_id'], if_not_exists=True)

    # 11. end_use_questionnaires
    op.create_table(
        'end_use_questionnaires',
        sa.Column('questionnaire_id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('tenants.tenant_id', ondelete='CASCADE'), nullable=False),
        sa.Column('party_name', sa.String(255), nullable=False),
        sa.Column('shipment_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('form_version', sa.String(50), nullable=False, server_default='EUU-2026.1'),
        sa.Column('end_user_category', sa.String(50), nullable=False, server_default='COMMERCIAL'),
        sa.Column('military_end_use', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('wmd_nuclear_application', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('intended_use_description', sa.Text(), nullable=True),
        sa.Column('status', sa.String(50), nullable=False, server_default='APPROVED'),
        sa.Column('valid_until', sa.DateTime(timezone=True), nullable=True),
        sa.Column('submitted_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.user_id', ondelete='SET NULL'), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        if_not_exists=True,
    )
    op.create_index('ix_end_use_questionnaires_party_name', 'end_use_questionnaires', ['party_name'], if_not_exists=True)
    op.create_index('ix_end_use_questionnaires_tenant_id', 'end_use_questionnaires', ['tenant_id'], if_not_exists=True)


def downgrade() -> None:
    op.drop_table('end_use_questionnaires', if_exists=True)
    op.drop_table('country_embargo_rules', if_exists=True)
    op.drop_table('entity_ownerships', if_exists=True)
    op.drop_table('suppression_rules', if_exists=True)
    op.drop_table('screening_dispositions', if_exists=True)
    op.drop_table('screening_cases', if_exists=True)
    op.drop_table('screening_records', if_exists=True)
    op.drop_table('tenant_screening_configs', if_exists=True)
    op.drop_table('sanctions_aliases', if_exists=True)
    op.drop_table('sanctions_entries', if_exists=True)
    op.drop_table('sanctions_lists', if_exists=True)
