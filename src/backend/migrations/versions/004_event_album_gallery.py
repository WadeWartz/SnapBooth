"""Add Event Album & Gallery persistence and outbox support.

Revision ID: 004_event_album_gallery
Revises: 003_create_photos_table
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "004_event_album_gallery"
down_revision: Union[str, None] = "003_create_photos_table"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("check_photo_status", "photos", type_="check")
    op.add_column(
        "photos",
        sa.Column("content_sha256", sa.CHAR(length=64), nullable=True),
    )
    op.add_column(
        "photos",
        sa.Column("status_before_hidden", sa.String(length=20), nullable=True),
    )
    op.alter_column(
        "photos",
        "status",
        existing_type=sa.String(length=20),
        server_default="pending",
        existing_nullable=False,
    )
    op.create_check_constraint(
        "check_photo_status",
        "photos",
        "status IN ('pending', 'approved', 'rejected', 'hidden')",
    )
    op.create_check_constraint(
        "ck_photos_check_photo_hidden_state",
        "photos",
        "(status = 'hidden' AND status_before_hidden IN ('pending', 'approved', 'rejected')) "
        "OR (status <> 'hidden' AND status_before_hidden IS NULL)",
    )
    op.create_index(
        "uq_photos_event_guest_content_sha256",
        "photos",
        ["event_id", "guest_session_id", "content_sha256"],
        unique=True,
        postgresql_where=sa.text(
            "guest_session_id IS NOT NULL AND content_sha256 IS NOT NULL"
        ),
    )
    op.create_index(
        "idx_photos_album_page",
        "photos",
        ["event_id", sa.text("created_at DESC"), sa.text("id DESC")],
        unique=False,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    op.create_table(
        "photo_submission_keys",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("guest_session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("payload_sha256", sa.CHAR(length=64), nullable=False),
        sa.Column("photo_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "length(idempotency_key) > 0",
            name="check_photo_submission_key_not_empty",
        ),
        sa.CheckConstraint(
            "length(payload_sha256) = 64",
            name="check_photo_submission_payload_sha256",
        ),
        sa.ForeignKeyConstraint(
            ["guest_session_id"],
            ["guest_sessions.id"],
            name="fk_photo_submission_keys_guest_session_id_guest_sessions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["photo_id"],
            ["photos.id"],
            name="fk_photo_submission_keys_photo_id_photos",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_photo_submission_keys"),
        sa.UniqueConstraint(
            "guest_session_id",
            "idempotency_key",
            name="uq_photo_submission_keys_guest_key",
        ),
    )

    op.create_table(
        "photo_event_outbox",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("event_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("photo_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("work_type", sa.String(length=40), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "attempt_count",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
        sa.Column(
            "available_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("lease_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "attempt_count >= 0",
            name="check_photo_outbox_attempt_count",
        ),
        sa.CheckConstraint(
            "work_type IN ('new_photo_approved', 'photo_removed', "
            "'event_unavailable', 'delete_cloudinary_media')",
            name="check_photo_outbox_work_type",
        ),
        sa.ForeignKeyConstraint(
            ["event_id"],
            ["events.id"],
            name="fk_photo_event_outbox_event_id_events",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["photo_id"],
            ["photos.id"],
            name="fk_photo_event_outbox_photo_id_photos",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_photo_event_outbox"),
    )
    op.create_index(
        "idx_photo_event_outbox_due",
        "photo_event_outbox",
        ["available_at", "created_at"],
        unique=False,
        postgresql_where=sa.text("delivered_at IS NULL"),
    )
    op.create_index(
        "idx_photo_event_outbox_event_created",
        "photo_event_outbox",
        ["event_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("idx_photo_event_outbox_event_created", table_name="photo_event_outbox")
    op.drop_index("idx_photo_event_outbox_due", table_name="photo_event_outbox")
    op.drop_table("photo_event_outbox")
    op.drop_table("photo_submission_keys")
    op.drop_index("idx_photos_album_page", table_name="photos")
    op.drop_index("uq_photos_event_guest_content_sha256", table_name="photos")

    op.drop_constraint(
        "ck_photos_check_photo_hidden_state",
        "photos",
        type_="check",
    )
    op.execute(
        "UPDATE photos "
        "SET status = COALESCE(status_before_hidden, 'approved'), "
        "status_before_hidden = NULL "
        "WHERE status = 'hidden'"
    )
    op.drop_constraint("check_photo_status", "photos", type_="check")
    op.drop_column("photos", "status_before_hidden")
    op.drop_column("photos", "content_sha256")
    op.alter_column(
        "photos",
        "status",
        existing_type=sa.String(length=20),
        server_default="approved",
        existing_nullable=False,
    )
    op.create_check_constraint(
        "check_photo_status",
        "photos",
        "status IN ('pending', 'approved', 'rejected')",
    )
