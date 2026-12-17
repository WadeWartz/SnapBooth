"""Add persistent session revision for account suspension.

Revision ID: 005_admin_session_revision
Revises: 004_event_album_gallery
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "005_admin_session_revision"
down_revision: Union[str, None] = "004_event_album_gallery"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "session_revision",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("users", "session_revision")
