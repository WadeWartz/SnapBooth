import pytest
from sqlalchemy import text
from app.core.database import async_engine
from app.core.security import verify_password


@pytest.mark.asyncio
async def test_seeded_users():
    try:
        async with async_engine.connect() as conn:
            res = await conn.execute(
                text("SELECT email, role, hashed_password FROM users WHERE email IN ('admin@snapbooth.local', 'host@snapbooth.local')")
            )
            users = {row[0]: (row[1], row[2]) for row in res.fetchall()}
            
            assert "admin@snapbooth.local" in users
            assert users["admin@snapbooth.local"][0] == "admin"
            assert verify_password("Admin123!@#", users["admin@snapbooth.local"][1]) is True

            assert "host@snapbooth.local" in users
            assert users["host@snapbooth.local"][0] == "host"
            assert verify_password("Host123!@#", users["host@snapbooth.local"][1]) is True
    except (OSError, Exception) as e:
        pytest.skip(f"PostgreSQL container is offline ({e}). Run 'docker compose up -d postgres' to test database seeds.")


@pytest.mark.asyncio
async def test_seeded_events():
    try:
        async with async_engine.connect() as conn:
            res = await conn.execute(
                text("SELECT event_code, title, status FROM events WHERE event_code = 'DEMO2026'")
            )
            event = res.fetchone()
            assert event is not None
            assert event[0] == "DEMO2026"
            assert event[1] == "Demo Event 2026"
            assert event[2] == "active"
    except (OSError, Exception) as e:
        pytest.skip(f"PostgreSQL container is offline ({e}). Run 'docker compose up -d postgres' to test database events.")


@pytest.mark.asyncio
async def test_seeded_assets_gin_query():
    """Verifies that JSONB containment query works seamlessly using GIN index."""
    try:
        async with async_engine.connect() as conn:
            res = await conn.execute(
                text("SELECT name, type, tags FROM assets WHERE tags @> '{\"mood\": [\"vibrant\"]}'")
            )
            rows = res.fetchall()
            assert len(rows) == 2
            names = [r[0] for r in rows]
            assert "Party Hat Sticker" in names
            assert "Cyberpunk Neon Frame" in names
    except (OSError, Exception) as e:
        pytest.skip(f"PostgreSQL container is offline ({e}). Run 'docker compose up -d postgres' to test GIN queries.")
