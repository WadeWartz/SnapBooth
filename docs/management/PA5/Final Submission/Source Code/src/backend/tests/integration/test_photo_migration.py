"""Opt-in migration upgrade/rollback verification on a disposable PostgreSQL only."""

import asyncio
import os
import re
import subprocess
import sys
import uuid
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine
from alembic.config import Config
from alembic.script import ScriptDirectory

from app.core.config import settings

BACKEND_DIR = Path(__file__).resolve().parents[2]
REVISION = "004_event_album_gallery"
PARENT_REVISION = "003_create_photos_table"


def _migration_command(url: str, *arguments: str) -> str:
    environment = os.environ.copy()
    environment["DATABASE_URL"] = url
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "alembic",
            "-c",
            "alembic.ini",
            *arguments,
        ],
        cwd=BACKEND_DIR,
        env=environment,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    if result.returncode:
        raise AssertionError(
            f"Alembic command failed ({arguments!r}): {result.stderr}"
        )
    return result.stdout + result.stderr


def _database_url() -> str:
    raw_url = os.environ.get("SNAPBOOTH_DISPOSABLE_TEST_DATABASE_URL")
    if not raw_url:
        pytest.skip(
            "Set SNAPBOOTH_DISPOSABLE_TEST_DATABASE_URL to an explicitly disposable PostgreSQL database."
        )
    url = make_url(raw_url)
    if not url.drivername.startswith("postgresql"):
        pytest.fail("Migration tests require a PostgreSQL URL.")
    configured = make_url(settings.DATABASE_URL)
    if (
        url.host == configured.host
        and url.port == configured.port
        and url.database == configured.database
    ):
        pytest.fail(
            "The disposable migration URL must not target the configured application database."
        )
    if url.drivername == "postgresql":
        url = url.set(drivername="postgresql+asyncpg")
    return url.render_as_string(hide_password=False)


@pytest.mark.asyncio
async def test_album_migration_upgrade_and_downgrade_preserve_hidden_state():
    url = _database_url()
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    scripts = ScriptDirectory.from_config(config)
    migration = scripts.get_revision(REVISION)
    assert migration is not None
    assert migration.down_revision == PARENT_REVISION

    current = _migration_command(url, "current")
    if REVISION in current:
        _migration_command(url, "downgrade", PARENT_REVISION)
    elif current.strip() and re.search(r"\b(?:005|006|007)_", current):
        pytest.fail("Disposable database has a migration newer than Feature 008.")
    elif PARENT_REVISION not in current:
        _migration_command(url, "upgrade", PARENT_REVISION)
    current = _migration_command(url, "current")
    assert PARENT_REVISION in current

    engine = create_async_engine(url, pool_pre_ping=True)
    user_id = uuid.uuid4()
    event_id = uuid.uuid4()
    photo_id = uuid.uuid4()
    email = f"feature008-migration-{uuid.uuid4().hex}@example.test"
    try:
        async with engine.begin() as connection:
            await connection.execute(
                text(
                    "INSERT INTO users "
                    "(id, email, hashed_password, full_name, role, is_active) "
                    "VALUES (CAST(:id AS uuid), :email, 'test', 'Migration Test', "
                    "'host', true)"
                ),
                {"id": str(user_id), "email": email},
            )
            await connection.execute(
                text(
                    "INSERT INTO events "
                    "(id, host_id, title, event_code, qr_code_url, status) "
                    "VALUES (CAST(:id AS uuid), CAST(:host_id AS uuid), "
                    "'Migration Test', :event_code, 'https://example.test/qr.png', "
                    "'active')"
                ),
                {
                    "id": str(event_id),
                    "host_id": str(user_id),
                    "event_code": uuid.uuid4().hex[:8].upper(),
                },
            )
            await connection.execute(
                text(
                    "INSERT INTO photos "
                    "(id, event_id, public_id, uploader_name, image_url, "
                    "thumbnail_url, layout_type, status) VALUES "
                    "(CAST(:id AS uuid), CAST(:event_id AS uuid), :public_id, "
                    "'Migration Guest', 'https://example.test/photo.jpg', "
                    "'https://example.test/thumb.jpg', 'single', 'approved')"
                ),
                {
                    "id": str(photo_id),
                    "event_id": str(event_id),
                    "public_id": f"migration/{photo_id}",
                },
            )

        _migration_command(url, "upgrade", "head")
        async with engine.begin() as connection:
            revision_result = await connection.execute(
                text("SELECT version_num FROM alembic_version")
            )
            assert revision_result.scalar_one() == REVISION
            column_result = await connection.execute(
                text(
                    "SELECT column_default FROM information_schema.columns "
                    "WHERE table_name = 'photos' AND column_name = 'status'"
                )
            )
            assert "pending" in column_result.scalar_one()
            historical_hash = await connection.execute(
                text(
                    "SELECT content_sha256 FROM photos "
                    "WHERE id = CAST(:id AS uuid)"
                ),
                {"id": str(photo_id)},
            )
            assert historical_hash.scalar_one() is None
            check_result = await connection.execute(
                text(
                    "SELECT count(*) FROM pg_constraint "
                    "WHERE conrelid = 'photos'::regclass "
                    "AND conname IN ('check_photo_status', "
                    "'ck_photos_check_photo_hidden_state')"
                )
            )
            assert check_result.scalar_one() == 2
            index_result = await connection.execute(
                text(
                    "SELECT indexname, indexdef FROM pg_indexes "
                    "WHERE tablename = 'photos' "
                    "AND indexname IN ('uq_photos_event_guest_content_sha256', "
                    "'idx_photos_album_page')"
                )
            )
            indexes = {name: definition for name, definition in index_result}
            assert set(indexes) == {
                "uq_photos_event_guest_content_sha256",
                "idx_photos_album_page",
            }
            assert "WHERE" in indexes["uq_photos_event_guest_content_sha256"]
            await connection.execute(
                text(
                    "UPDATE photos SET status = 'hidden', "
                    "status_before_hidden = 'approved' WHERE id = CAST(:id AS uuid)"
                ),
                {"id": str(photo_id)},
            )

        _migration_command(url, "downgrade", PARENT_REVISION)
        async with engine.begin() as connection:
            restored_status = await connection.execute(
                text("SELECT status FROM photos WHERE id = CAST(:id AS uuid)"),
                {"id": str(photo_id)},
            )
            assert restored_status.scalar_one() == "approved"

        _migration_command(url, "upgrade", "head")
        async with engine.begin() as connection:
            foreign_keys = await connection.execute(
                text(
                    "SELECT conname FROM pg_constraint "
                    "WHERE conrelid IN ('photo_submission_keys'::regclass, "
                    "'photo_event_outbox'::regclass) AND contype = 'f'"
                )
            )
            assert len(list(foreign_keys)) == 4
    finally:
        async with engine.begin() as connection:
            await connection.execute(
                text("DELETE FROM photos WHERE id = CAST(:id AS uuid)"),
                {"id": str(photo_id)},
            )
            await connection.execute(
                text("DELETE FROM events WHERE id = CAST(:id AS uuid)"),
                {"id": str(event_id)},
            )
            await connection.execute(
                text("DELETE FROM users WHERE id = CAST(:id AS uuid)"),
                {"id": str(user_id)},
            )
        await engine.dispose()
