"""Create photos, photo_reactions, and reports tables for 3.4 Camera Capture & Persistence

Revision ID: 003_create_photos_table
Revises: 002_auth_and_reset_tokens
Create Date: 2026-11-18 14:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '003_create_photos_table'
down_revision: Union[str, None] = '002_auth_and_reset_tokens'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Table: photos (Persists captures from 3.4 Camera Capture functional group)
    op.create_table(
        'photos',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('event_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('guest_session_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('public_id', sa.String(length=255), nullable=False),
        sa.Column('uploader_name', sa.String(length=60), nullable=False),
        sa.Column('image_url', sa.Text(), nullable=False),
        sa.Column('thumbnail_url', sa.Text(), nullable=False),
        sa.Column('layout_type', sa.String(length=20), server_default='single', nullable=False),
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

    # 2. Table: photo_reactions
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

    # 3. Table: reports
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


def downgrade() -> None:
    op.drop_index('idx_reports_photo', table_name='reports')
    op.drop_table('reports')

    op.drop_index('idx_reactions_photo', table_name='photo_reactions')
    op.drop_table('photo_reactions')

    op.drop_index('idx_photos_deleted', table_name='photos')
    op.drop_index('idx_photos_public_id', table_name='photos')
    op.drop_index('idx_photos_event_status_created', table_name='photos')
    op.drop_table('photos')
