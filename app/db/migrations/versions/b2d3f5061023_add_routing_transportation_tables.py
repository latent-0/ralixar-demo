"""add E10 routing and transportation planning tables (Module M10)

Revision ID: b2d3f5061023
Revises: 538eec106119
Create Date: 2026-08-27 12:00:00.000000

Creates the eight Routing & Transportation Planning tables (transport network legs,
routing plans and options, VRP plans and trips, reroute proposals, slot inventory
and bookings) and enforces the standard tenant_isolation_policy RLS on the
tenant-scoped ones. transport_legs allows global rows (tenant_id NULL), so its
policy also admits NULL-tenant rows for read.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = 'b2d3f5061023'
down_revision: Union[str, Sequence[str], None] = '538eec106119'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Strict tenant-only tables.
RLS_TABLES = [
    'routing_plans', 'route_options', 'vrp_plans', 'vrp_trips',
    'reroute_proposals', 'slot_inventories', 'slot_bookings',
]


def upgrade() -> None:
    # --- transport_legs (network model, allows global rows) ---
    op.create_table(
        'transport_legs',
        sa.Column('leg_id', sa.UUID(), nullable=False),
        sa.Column('tenant_id', sa.UUID(), nullable=True),
        sa.Column('from_node_id', sa.UUID(), nullable=False),
        sa.Column('to_node_id', sa.UUID(), nullable=False),
        sa.Column('mode', sa.String(length=10), nullable=False),
        sa.Column('carrier', sa.String(length=100), nullable=True),
        sa.Column('service_name', sa.String(length=100), nullable=True),
        sa.Column('cost_amount', sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column('cost_currency', sa.String(length=3), nullable=False, server_default='INR'),
        sa.Column('transit_hours', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('reliability', sa.Numeric(precision=5, scale=4), nullable=False, server_default='0.9'),
        sa.Column('capacity_units', sa.Integer(), nullable=True),
        sa.Column('valid_from', sa.Date(), nullable=True),
        sa.Column('valid_to', sa.Date(), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='ACTIVE'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.tenant_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['from_node_id'], ['node_master.node_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['to_node_id'], ['node_master.node_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('leg_id'),
    )
    op.create_index(op.f('ix_transport_legs_tenant_id'), 'transport_legs', ['tenant_id'])
    op.create_index(op.f('ix_transport_legs_from_node_id'), 'transport_legs', ['from_node_id'])
    op.create_index(op.f('ix_transport_legs_to_node_id'), 'transport_legs', ['to_node_id'])

    # --- routing_plans ---
    op.create_table(
        'routing_plans',
        sa.Column('plan_id', sa.UUID(), nullable=False),
        sa.Column('tenant_id', sa.UUID(), nullable=False),
        sa.Column('shipment_id', sa.UUID(), nullable=True),
        sa.Column('origin_node_id', sa.UUID(), nullable=False),
        sa.Column('dest_node_id', sa.UUID(), nullable=False),
        sa.Column('allowed_modes', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('cargo_units', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('objective_requested', sa.String(length=20), nullable=False, server_default='ALL'),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='PLANNED'),
        sa.Column('chosen_option_id', sa.UUID(), nullable=True),
        sa.Column('chosen_reason', sa.Text(), nullable=True),
        sa.Column('is_override', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('created_by', sa.UUID(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.tenant_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['shipment_id'], ['shipments.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['origin_node_id'], ['node_master.node_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['dest_node_id'], ['node_master.node_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by'], ['users.user_id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('plan_id'),
    )
    op.create_index(op.f('ix_routing_plans_tenant_id'), 'routing_plans', ['tenant_id'])
    op.create_index(op.f('ix_routing_plans_shipment_id'), 'routing_plans', ['shipment_id'])

    # --- route_options ---
    op.create_table(
        'route_options',
        sa.Column('option_id', sa.UUID(), nullable=False),
        sa.Column('plan_id', sa.UUID(), nullable=False),
        sa.Column('tenant_id', sa.UUID(), nullable=False),
        sa.Column('option_type', sa.String(length=20), nullable=False),
        sa.Column('total_cost', sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column('cost_currency', sa.String(length=3), nullable=False, server_default='INR'),
        sa.Column('total_transit_hours', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('reliability_score', sa.Numeric(precision=6, scale=5), nullable=False),
        sa.Column('legs', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('basis', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('assumptions', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['plan_id'], ['routing_plans.plan_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.tenant_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('option_id'),
    )
    op.create_index(op.f('ix_route_options_plan_id'), 'route_options', ['plan_id'])
    op.create_index(op.f('ix_route_options_tenant_id'), 'route_options', ['tenant_id'])

    # --- vrp_plans ---
    op.create_table(
        'vrp_plans',
        sa.Column('vrp_plan_id', sa.UUID(), nullable=False),
        sa.Column('tenant_id', sa.UUID(), nullable=False),
        sa.Column('depot_node_id', sa.UUID(), nullable=False),
        sa.Column('window_start', sa.DateTime(timezone=True), nullable=False),
        sa.Column('window_end', sa.DateTime(timezone=True), nullable=False),
        sa.Column('fleet', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('solver_used', sa.String(length=30), nullable=False, server_default='unknown'),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='PLANNED'),
        sa.Column('created_by', sa.UUID(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.tenant_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['depot_node_id'], ['node_master.node_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by'], ['users.user_id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('vrp_plan_id'),
    )
    op.create_index(op.f('ix_vrp_plans_tenant_id'), 'vrp_plans', ['tenant_id'])

    # --- vrp_trips ---
    op.create_table(
        'vrp_trips',
        sa.Column('trip_id', sa.UUID(), nullable=False),
        sa.Column('vrp_plan_id', sa.UUID(), nullable=False),
        sa.Column('tenant_id', sa.UUID(), nullable=False),
        sa.Column('vehicle_ref', sa.String(length=50), nullable=True),
        sa.Column('driver_ref', sa.String(length=100), nullable=True),
        sa.Column('sequence', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('stops', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('total_distance_km', sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column('total_time_hours', sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='PLANNED'),
        sa.Column('accepted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['vrp_plan_id'], ['vrp_plans.vrp_plan_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.tenant_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('trip_id'),
    )
    op.create_index(op.f('ix_vrp_trips_vrp_plan_id'), 'vrp_trips', ['vrp_plan_id'])
    op.create_index(op.f('ix_vrp_trips_tenant_id'), 'vrp_trips', ['tenant_id'])

    # --- reroute_proposals ---
    op.create_table(
        'reroute_proposals',
        sa.Column('proposal_id', sa.UUID(), nullable=False),
        sa.Column('tenant_id', sa.UUID(), nullable=False),
        sa.Column('routing_plan_id', sa.UUID(), nullable=False),
        sa.Column('shipment_id', sa.UUID(), nullable=True),
        sa.Column('disruption_type', sa.String(length=30), nullable=False),
        sa.Column('disruption_detail', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('what_changed', sa.Text(), nullable=True),
        sa.Column('proposed_option', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('delta_cost', sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column('delta_transit_hours', sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column('risk_note', sa.Text(), nullable=True),
        sa.Column('policy_source', sa.String(length=20), nullable=False, server_default='RULE_BASED'),
        sa.Column('out_of_distribution', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='PENDING'),
        sa.Column('decided_by', sa.UUID(), nullable=True),
        sa.Column('decided_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('rejection_reason', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.tenant_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['routing_plan_id'], ['routing_plans.plan_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['shipment_id'], ['shipments.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['decided_by'], ['users.user_id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('proposal_id'),
    )
    op.create_index(op.f('ix_reroute_proposals_tenant_id'), 'reroute_proposals', ['tenant_id'])
    op.create_index(op.f('ix_reroute_proposals_routing_plan_id'), 'reroute_proposals', ['routing_plan_id'])

    # --- slot_inventories ---
    op.create_table(
        'slot_inventories',
        sa.Column('slot_id', sa.UUID(), nullable=False),
        sa.Column('tenant_id', sa.UUID(), nullable=False),
        sa.Column('facility_node_id', sa.UUID(), nullable=False),
        sa.Column('slot_start', sa.DateTime(timezone=True), nullable=False),
        sa.Column('slot_end', sa.DateTime(timezone=True), nullable=False),
        sa.Column('capacity', sa.Integer(), nullable=False),
        sa.Column('booked_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('is_integrated', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.tenant_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['facility_node_id'], ['node_master.node_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('slot_id'),
    )
    op.create_index(op.f('ix_slot_inventories_tenant_id'), 'slot_inventories', ['tenant_id'])
    op.create_index(op.f('ix_slot_inventories_facility_node_id'), 'slot_inventories', ['facility_node_id'])

    # --- slot_bookings ---
    op.create_table(
        'slot_bookings',
        sa.Column('booking_id', sa.UUID(), nullable=False),
        sa.Column('tenant_id', sa.UUID(), nullable=False),
        sa.Column('slot_id', sa.UUID(), nullable=True),
        sa.Column('facility_node_id', sa.UUID(), nullable=False),
        sa.Column('trip_id', sa.UUID(), nullable=True),
        sa.Column('requested_start', sa.DateTime(timezone=True), nullable=False),
        sa.Column('requested_end', sa.DateTime(timezone=True), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='HELD'),
        sa.Column('adherence', sa.String(length=20), nullable=True),
        sa.Column('queue_time_minutes', sa.Numeric(precision=8, scale=2), nullable=True),
        sa.Column('created_by', sa.UUID(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.tenant_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['slot_id'], ['slot_inventories.slot_id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['facility_node_id'], ['node_master.node_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['trip_id'], ['vrp_trips.trip_id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['created_by'], ['users.user_id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('booking_id'),
    )
    op.create_index(op.f('ix_slot_bookings_tenant_id'), 'slot_bookings', ['tenant_id'])
    op.create_index(op.f('ix_slot_bookings_facility_node_id'), 'slot_bookings', ['facility_node_id'])
    op.create_index(op.f('ix_slot_bookings_trip_id'), 'slot_bookings', ['trip_id'])

    # --- RLS: standard tenant isolation on tenant-scoped tables ---
    for table in RLS_TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY;")
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_policy ON {table};")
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

    # transport_legs: tenant rows isolated, global rows (tenant_id NULL) readable by all.
    op.execute("ALTER TABLE transport_legs ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE transport_legs FORCE ROW LEVEL SECURITY;")
    op.execute("DROP POLICY IF EXISTS tenant_isolation_policy ON transport_legs;")
    op.execute("""
        CREATE POLICY tenant_isolation_policy ON transport_legs
        AS PERMISSIVE FOR ALL
        USING (
            current_setting('app.bypass_rls', true) = 'on'
            OR tenant_id IS NULL
            OR tenant_id = nullif(current_setting('app.current_tenant_id', true), '')::uuid
        )
        WITH CHECK (
            current_setting('app.bypass_rls', true) = 'on'
            OR tenant_id = nullif(current_setting('app.current_tenant_id', true), '')::uuid
        );
    """)


def downgrade() -> None:
    for table in RLS_TABLES + ['transport_legs']:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_policy ON {table};")
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;")

    op.drop_table('slot_bookings')
    op.drop_table('slot_inventories')
    op.drop_table('reroute_proposals')
    op.drop_table('vrp_trips')
    op.drop_table('vrp_plans')
    op.drop_table('route_options')
    op.drop_table('routing_plans')
    op.drop_table('transport_legs')
