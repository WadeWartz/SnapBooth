"""Initial baseline schema creating core tables and indexes

Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-11-06 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001_initial_schema'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 0. Enable pgcrypto extension for gen_random_uuid()
    op.execute('CREATE EXTENSION IF NOT EXISTS "pgcrypto"')

    # 1. Table: users
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('hashed_password', sa.String(length=255), nullable=False),
        sa.Column('full_name', sa.String(length=100), nullable=False),
        sa.Column('role', sa.String(length=20), server_default='host', nullable=False),
        sa.Column('avatar_url', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("role IN ('admin', 'host')", name='check_user_role'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_users_email', 'users', ['email'], unique=True)
    op.create_index('idx_users_deleted', 'users', ['deleted_at'], unique=False)

    # 2. Table: events
    op.create_table(
        'events',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('host_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('title', sa.String(length=150), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('event_code', sa.String(length=8), nullable=False),
        sa.Column('qr_code_url', sa.Text(), nullable=False),
        sa.Column('status', sa.String(length=20), server_default='draft', nullable=False),
        sa.Column('is_moderated', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.Column('countdown_sec', sa.Integer(), server_default='5', nullable=False),
        sa.Column('allowed_layouts', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text('\'["1x4", "2x2"]\'::jsonb'), nullable=False),
        sa.Column('start_time', sa.DateTime(timezone=True), nullable=True),
        sa.Column('end_time', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("countdown_sec IN (3, 5, 10)", name='check_event_countdown'),
        sa.CheckConstraint("status IN ('draft', 'active', 'locked', 'archived')", name='check_event_status'),
        sa.ForeignKeyConstraint(['host_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_events_code', 'events', ['event_code'], unique=True)
    op.create_index('idx_events_host', 'events', ['host_id'], unique=False)
    op.create_index('idx_events_status_deleted', 'events', ['status', 'deleted_at'], unique=False)

    # 3. Table: guest_sessions
    op.create_table(
        'guest_sessions',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('event_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('display_name', sa.String(length=60), server_default='Khách tham gia', nullable=False),
        sa.Column('device_fingerprint', sa.Text(), nullable=True),
        sa.Column('token_hash', sa.String(length=255), nullable=False),
        sa.Column('joined_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('last_active_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['event_id'], ['events.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_guest_sessions_event', 'guest_sessions', ['event_id'], unique=False)
    op.create_index('idx_guest_sessions_token', 'guest_sessions', ['token_hash'], unique=True)

    # 4. Table: photos
    op.create_table(
        'photos',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('event_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('guest_session_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('public_id', sa.String(length=255), nullable=False),
        sa.Column('uploader_name', sa.String(length=60), nullable=False),
        sa.Column('image_url', sa.Text(), nullable=False),
        sa.Column('thumbnail_url', sa.Text(), nullable=False),
        sa.Column('layout_type', sa.String(length=20), server_default='1x4', nullable=False),
        sa.Column('status', sa.String(length=20), server_default='approved', nullable=False),
        sa.Column('is_favorite', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.Column('canvas_metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("layout_type IN ('1x4', '2x2', 'polaroid', 'single')", name='check_photo_layout'),
        sa.CheckConstraint("status IN ('pending', 'approved', 'rejected')", name='check_photo_status'),
        sa.ForeignKeyConstraint(['event_id'], ['events.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['guest_session_id'], ['guest_sessions.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_photos_event_status_created', 'photos', ['event_id', 'status', sa.text('created_at DESC')], unique=False)
    op.create_index('idx_photos_public_id', 'photos', ['public_id'], unique=False)
    op.create_index('idx_photos_deleted', 'photos', ['deleted_at'], unique=False)

    # 5. Table: assets
    op.create_table(
        'assets',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('public_id', sa.String(length=255), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('type', sa.String(length=30), nullable=False),
        sa.Column('file_url', sa.Text(), nullable=False),
        sa.Column('preview_url', sa.Text(), nullable=True),
        sa.Column('tags', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text('\'{}\'::jsonb'), nullable=False),
        sa.Column('is_system', sa.Boolean(), server_default=sa.text('true'), nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("type IN ('sticker', 'frame', 'filter', 'background')", name='check_asset_type'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_assets_type_active', 'assets', ['type', 'is_active'], unique=False)
    op.create_index('idx_assets_public_id', 'assets', ['public_id'], unique=False)
    op.create_index('idx_assets_tags_gin', 'assets', ['tags'], unique=False, postgresql_using='gin')

    # 6. Table: photo_reactions
    op.create_table(
        'photo_reactions',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('photo_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('guest_session_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('reaction_type', sa.String(length=20), server_default='heart', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("reaction_type IN ('heart', 'fire', 'cheer')", name='check_reaction_type'),
        sa.ForeignKeyConstraint(['guest_session_id'], ['guest_sessions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['photo_id'], ['photos.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_reactions_photo', 'photo_reactions', ['photo_id'], unique=False)

    # 7. Table: reports
    op.create_table(
        'reports',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('photo_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('reporter_name', sa.String(length=60), nullable=False),
        sa.Column('reason', sa.Text(), nullable=False),
        sa.Column('status', sa.String(length=20), server_default='pending', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('pending', 'reviewed', 'dismissed')", name='check_report_status'),
        sa.ForeignKeyConstraint(['photo_id'], ['photos.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_reports_photo', 'reports', ['photo_id'], unique=False)

    # 8. Table: audit_logs
    op.create_table(
        'audit_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('action', sa.String(length=100), nullable=False),
        sa.Column('target_type', sa.String(length=50), nullable=False),
        sa.Column('target_id', sa.String(length=64), nullable=False),
        sa.Column('details', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('ip_address', sa.String(length=45), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_audit_logs_user', 'audit_logs', ['user_id'], unique=False)


def downgrade() -> None:
    # Drop tables in reverse dependency order
    op.drop_index('idx_audit_logs_user', table_name='audit_logs')
    op.drop_table('audit_logs')

    op.drop_index('idx_reports_photo', table_name='reports')
    op.drop_table('reports')

    op.drop_index('idx_reactions_photo', table_name='photo_reactions')
    op.drop_table('photo_reactions')

    op.drop_index('idx_assets_tags_gin', table_name='assets', postgresql_using='gin')
    op.drop_index('idx_assets_public_id', table_name='assets')
    op.drop_index('idx_assets_type_active', table_name='assets')
    op.drop_table('assets')

    op.drop_index('idx_photos_deleted', table_name='photos')
    op.drop_index('idx_photos_public_id', table_name='photos')
    op.drop_index('idx_photos_event_status_created', table_name='photos')
    op.drop_table('photos')

    op.drop_index('idx_guest_sessions_token', table_name='guest_sessions')
    op.drop_index('idx_guest_sessions_event', table_name='guest_sessions')
    op.drop_table('guest_sessions')

    op.drop_index('idx_events_status_deleted', table_name='events')
    op.drop_index('idx_events_host', table_name='events')
    op.drop_index('idx_events_code', table_name='events')
    op.drop_table('events')

    op.drop_index('idx_users_deleted', table_name='users')
    op.drop_index('idx_users_email', table_name='users')
    op.drop_table('users')
