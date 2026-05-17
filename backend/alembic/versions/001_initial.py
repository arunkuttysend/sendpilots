"""Initial schema

Revision ID: 001
Revises:
Create Date: 2026-05-17

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Enable UUID extension
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')

    # Workspaces
    op.create_table('workspaces',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('slug', sa.String(), unique=True, nullable=False),
        sa.Column('plan', sa.String(), default='starter'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()')),
    )

    # Users (profile extension - auth handled by Supabase)
    op.create_table('users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('email', sa.String(), nullable=False),
        sa.Column('full_name', sa.String()),
        sa.Column('avatar_url', sa.String()),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()')),
    )
    op.create_index('idx_users_email', 'users', ['email'], unique=True)

    # Workspace members
    op.create_table('workspace_members',
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('role', sa.String(), default='member'),
        sa.Column('invited_at', sa.DateTime(), server_default=sa.text('now()')),
        sa.Column('accepted_at', sa.DateTime()),
        sa.ForeignKeyConstraint(['workspace_id'], ['workspaces.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint(['workspace_id', 'user_id']),
    )

    # Inboxes
    op.create_table('inboxes',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('email_address', sa.String(), nullable=False),
        sa.Column('provider', sa.String(), nullable=False),
        sa.Column('oauth_access_token', sa.String()),
        sa.Column('oauth_refresh_token', sa.String()),
        sa.Column('oauth_expires_at', sa.DateTime()),
        sa.Column('smtp_host', sa.String()),
        sa.Column('smtp_port', sa.Integer()),
        sa.Column('smtp_username', sa.String()),
        sa.Column('smtp_password_encrypted', sa.String()),
        sa.Column('health_score', sa.Integer(), default=100),
        sa.Column('bounce_rate', sa.Numeric(5, 2), default=0),
        sa.Column('spam_rate', sa.Numeric(5, 2), default=0),
        sa.Column('warmup_score', sa.Integer(), default=0),
        sa.Column('days_active', sa.Integer(), default=0),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('rotation_weight', sa.Integer(), default=100),
        sa.Column('tags', postgresql.ARRAY(sa.String())),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['workspace_id'], ['workspaces.id'], ondelete='CASCADE'),
    )
    op.create_index('idx_inboxes_workspace', 'inboxes', ['workspace_id'])

    # Contacts
    op.create_table('contacts',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('email', sa.String(), nullable=False),
        sa.Column('first_name', sa.String()),
        sa.Column('last_name', sa.String()),
        sa.Column('phone', sa.String()),
        sa.Column('company', sa.String()),
        sa.Column('job_title', sa.String()),
        sa.Column('linkedin_url', sa.String()),
        sa.Column('custom_fields', postgresql.JSONB, default={}),
        sa.Column('tags', postgresql.ARRAY(sa.String())),
        sa.Column('source', sa.String()),
        sa.Column('last_contacted_at', sa.DateTime()),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['workspace_id'], ['workspaces.id'], ondelete='CASCADE'),
    )
    op.create_index('idx_contacts_workspace', 'contacts', ['workspace_id'])
    op.create_index('idx_contacts_email', 'contacts', ['email'])

    # Campaigns
    op.create_table('campaigns',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('status', sa.String(), default='draft'),
        sa.Column('flow_definition', postgresql.JSONB, nullable=False, default={'nodes': [], 'edges': []}),
        sa.Column('goal_type', sa.String()),
        sa.Column('target_ICP', sa.String()),
        sa.Column('created_by', postgresql.UUID(as_uuid=True)),
        sa.Column('launched_at', sa.DateTime()),
        sa.Column('completed_at', sa.DateTime()),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['workspace_id'], ['workspaces.id'], ondelete='CASCADE'),
    )
    op.create_index('idx_campaigns_workspace', 'campaigns', ['workspace_id'])

    # Campaign journeys
    op.create_table('campaign_journeys',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('uuid_generate_v4()')),
        sa.Column('campaign_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('contact_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('current_node_id', sa.String()),
        sa.Column('journey_state', postgresql.JSONB, default={}),
        sa.Column('status', sa.String(), default='active'),
        sa.Column('entered_at', sa.DateTime(), server_default=sa.text('now()')),
        sa.Column('last_activity_at', sa.DateTime()),
        sa.Column('completed_at', sa.DateTime()),
        sa.ForeignKeyConstraint(['campaign_id'], ['campaigns.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['contact_id'], ['contacts.id'], ondelete='CASCADE'),
    )
    op.create_index('idx_journeys_campaign', 'campaign_journeys', ['campaign_id'])
    op.create_index('idx_journeys_contact', 'campaign_journeys', ['contact_id'])


def downgrade() -> None:
    op.drop_table('campaign_journeys')
    op.drop_table('campaigns')
    op.drop_table('contacts')
    op.drop_table('inboxes')
    op.drop_table('workspace_members')
    op.drop_table('users')
    op.drop_table('workspaces')