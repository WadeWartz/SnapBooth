"""
Integration tests for the Sticker & Asset Management API.

Covers:
  US1 — Browse & filter assets  (T006)
  US2 — Upload assets            (T009)
  US3 — AI recommendations       (T011)
  US4 — Ownership & soft delete  (T013)

All Cloudinary SDK calls are mocked via unittest.mock.patch so the suite runs
without real credentials.
"""

import json
import uuid
from typing import AsyncGenerator
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_host, require_admin
from app.db.session import get_db
from app.models.asset import Asset
from app.models.user import User
from main import app

# ---------------------------------------------------------------------------
# Cloudinary mock helpers
# ---------------------------------------------------------------------------

MOCK_UPLOAD_RESULT = {
    "secure_url": "https://res.cloudinary.com/demo/image/upload/v1700000000/snapbooth/assets/test-sticker.png",
    "public_id": "snapbooth/assets/test-sticker",
    "resource_type": "image",
}

MOCK_PREVIEW_URL = (
    "https://res.cloudinary.com/demo/image/upload/c_fit,w_160,h_160,f_auto,q_auto"
    "/v1700000000/snapbooth/assets/test-sticker.png"
)


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
async def admin_user(db_session: AsyncSession) -> User:
    """Create and persist a seeded Admin user for auth override."""
    user = User(
        id=uuid.uuid4(),
        email="test-admin@snapbooth.local",
        hashed_password="$2b$12$fakehash",
        role="admin",
        is_active=True,
        full_name="Test Admin",
    )
    db_session.add(user)
    await db_session.flush()
    return user


@pytest.fixture()
async def host_user(db_session: AsyncSession) -> User:
    """Create and persist a seeded Host user for auth override."""
    user = User(
        id=uuid.uuid4(),
        email="test-host@snapbooth.local",
        hashed_password="$2b$12$fakehash",
        role="host",
        is_active=True,
        full_name="Test Host",
    )
    db_session.add(user)
    await db_session.flush()
    return user


@pytest.fixture()
async def another_host_user(db_session: AsyncSession) -> User:
    """A second Host user for cross-user permission tests."""
    user = User(
        id=uuid.uuid4(),
        email="test-host2@snapbooth.local",
        hashed_password="$2b$12$fakehash",
        role="host",
        is_active=True,
        full_name="Test Host 2",
    )
    db_session.add(user)
    await db_session.flush()
    return user


@pytest.fixture()
async def system_sticker(db_session: AsyncSession, admin_user: User) -> Asset:
    """Seed a system-level sticker with birthday theme."""
    asset = Asset(
        id=uuid.uuid4(),
        name="Birthday Star",
        type="sticker",
        file_url="https://res.cloudinary.com/demo/image/upload/v1/snapbooth/assets/star.png",
        preview_url="https://res.cloudinary.com/demo/image/upload/c_fit,w_160,h_160/v1/snapbooth/assets/star.png",
        tags={"theme": ["birthday"], "mood": ["happy"], "color": ["yellow"]},
        is_system=True,
        is_active=True,
        created_by=admin_user.id,
        public_id="snapbooth/assets/star",
    )
    db_session.add(asset)
    await db_session.flush()
    return asset


@pytest.fixture()
async def others_sticker(db_session: AsyncSession, host_user: User) -> Asset:
    """Seed an asset with 'Others' theme — should be excluded from AI feed."""
    asset = Asset(
        id=uuid.uuid4(),
        name="Unnamed Sticker",
        type="sticker",
        file_url="https://res.cloudinary.com/demo/image/upload/v1/snapbooth/assets/unnamed.png",
        preview_url=None,
        tags={"theme": ["Others"], "mood": [], "color": []},
        is_system=False,
        is_active=True,
        created_by=host_user.id,
        public_id="snapbooth/assets/unnamed",
    )
    db_session.add(asset)
    await db_session.flush()
    return asset


@pytest.fixture()
async def host_sticker(db_session: AsyncSession, host_user: User) -> Asset:
    """Seed a host-owned sticker for ownership tests."""
    asset = Asset(
        id=uuid.uuid4(),
        name="Host Custom Frame",
        type="frame",
        file_url="https://res.cloudinary.com/demo/image/upload/v1/snapbooth/assets/frame.png",
        preview_url=None,
        tags={"theme": ["wedding"], "mood": ["romantic"], "color": ["white"]},
        is_system=False,
        is_active=True,
        created_by=host_user.id,
        public_id="snapbooth/assets/frame",
    )
    db_session.add(asset)
    await db_session.flush()
    return asset


# ---------------------------------------------------------------------------
# Convenience: build client with auth override
# ---------------------------------------------------------------------------


async def _make_client(
    db_session: AsyncSession,
    current_user: User,
) -> AsyncGenerator[AsyncClient, None]:
    """Return an AsyncClient with DB and auth dependency overrides applied."""

    async def override_get_db():
        try:
            yield db_session
            await db_session.commit()
        except Exception:
            await db_session.rollback()
            raise

    async def override_get_current_user():
        return current_user

    async def override_require_host():
        return current_user

    async def override_require_admin():
        if current_user.role != "admin":
            from fastapi import HTTPException, status
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")
        return current_user

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[require_host] = override_require_host
    app.dependency_overrides[require_admin] = override_require_admin

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client

    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# T006 — US1: Browse & filter assets
# ---------------------------------------------------------------------------


class TestBrowseAssets:
    """US1 — GET /api/v1/assets"""

    @pytest.mark.asyncio
    async def test_list_all_active_assets(
        self, db_session: AsyncSession, admin_user: User, system_sticker: Asset
    ):
        """Should return all is_active=True assets in uniform response."""
        async for client in _make_client(db_session, admin_user):
            resp = await client.get("/api/v1/assets")
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert "items" in body["data"]
        assert body["data"]["total"] >= 1

    @pytest.mark.asyncio
    async def test_filter_by_type(
        self, db_session: AsyncSession, admin_user: User, system_sticker: Asset, host_sticker: Asset
    ):
        """Filter by type=sticker should return only stickers."""
        async for client in _make_client(db_session, admin_user):
            resp = await client.get("/api/v1/assets?type=sticker")
        assert resp.status_code == 200
        body = resp.json()
        for item in body["data"]["items"]:
            assert item["type"] == "sticker"

    @pytest.mark.asyncio
    async def test_filter_by_theme_tag(
        self, db_session: AsyncSession, admin_user: User, system_sticker: Asset
    ):
        """Filter by theme=birthday should return only birthday-tagged assets."""
        async for client in _make_client(db_session, admin_user):
            resp = await client.get("/api/v1/assets?theme=birthday")
        assert resp.status_code == 200
        body = resp.json()
        for item in body["data"]["items"]:
            assert "birthday" in item["tags"]["theme"]

    @pytest.mark.asyncio
    async def test_pagination(
        self, db_session: AsyncSession, admin_user: User, system_sticker: Asset
    ):
        """Pagination metadata should be present and consistent."""
        async for client in _make_client(db_session, admin_user):
            resp = await client.get("/api/v1/assets?page=1&limit=5")
        assert resp.status_code == 200
        body = resp.json()
        data = body["data"]
        assert data["page"] == 1
        assert data["limit"] == 5
        assert len(data["items"]) <= 5

    @pytest.mark.asyncio
    async def test_response_contains_preview_url(
        self, db_session: AsyncSession, admin_user: User, system_sticker: Asset
    ):
        """Each item in the list should include a preview_url field."""
        async for client in _make_client(db_session, admin_user):
            resp = await client.get("/api/v1/assets")
        assert resp.status_code == 200
        body = resp.json()
        for item in body["data"]["items"]:
            assert "preview_url" in item


# ---------------------------------------------------------------------------
# T009 — US2: Upload assets
# ---------------------------------------------------------------------------


class TestUploadAsset:
    """US2 — POST /api/v1/assets/upload"""

    @pytest.mark.asyncio
    async def test_upload_png_with_full_tags(
        self, db_session: AsyncSession, admin_user: User
    ):
        """Admin should be able to upload PNG with explicit tags → HTTP 201."""
        tags_payload = json.dumps({"theme": ["birthday"], "mood": ["happy"], "color": ["red"]})

        with (
            patch(
                "app.services.cloudinary_service.upload_asset_image",
                new=AsyncMock(return_value=MOCK_UPLOAD_RESULT),
            ),
            patch(
                "app.services.cloudinary_service.build_preview_url",
                return_value=MOCK_PREVIEW_URL,
            ),
        ):
            async for client in _make_client(db_session, admin_user):
                with open("tests/fixtures/sample_sticker.png", "rb") as f:
                    resp = await client.post(
                        "/api/v1/assets/upload",
                        data={
                            "name": "Birthday Star",
                            "type": "sticker",
                            "tags": tags_payload,
                            "is_system": "true",
                        },
                        files={"file": ("sample_sticker.png", f, "image/png")},
                    )

        assert resp.status_code == 201
        body = resp.json()
        assert body["success"] is True
        assert body["data"]["name"] == "Birthday Star"
        assert "birthday" in body["data"]["tags"]["theme"]

    @pytest.mark.asyncio
    async def test_upload_without_tags_defaults_to_others(
        self, db_session: AsyncSession, host_user: User
    ):
        """Upload with no tags should auto-assign theme: ['Others']."""
        with (
            patch(
                "app.services.cloudinary_service.upload_asset_image",
                new=AsyncMock(return_value=MOCK_UPLOAD_RESULT),
            ),
            patch(
                "app.services.cloudinary_service.build_preview_url",
                return_value=MOCK_PREVIEW_URL,
            ),
        ):
            async for client in _make_client(db_session, host_user):
                with open("tests/fixtures/sample_sticker.png", "rb") as f:
                    resp = await client.post(
                        "/api/v1/assets/upload",
                        data={"name": "No Tags Sticker", "type": "sticker"},
                        files={"file": ("sample_sticker.png", f, "image/png")},
                    )

        assert resp.status_code == 201
        body = resp.json()
        assert body["data"]["tags"]["theme"] == ["Others"]

    @pytest.mark.asyncio
    async def test_upload_rejects_oversized_file(
        self, db_session: AsyncSession, host_user: User
    ):
        """Files > 5 MB should be rejected with HTTP 400."""
        large_bytes = b"X" * (5 * 1024 * 1024 + 1)

        async for client in _make_client(db_session, host_user):
            resp = await client.post(
                "/api/v1/assets/upload",
                data={"name": "Big File", "type": "sticker"},
                files={"file": ("big.png", large_bytes, "image/png")},
            )

        assert resp.status_code == 400
        assert resp.json()["success"] is False

    @pytest.mark.asyncio
    async def test_upload_rejects_invalid_content_type(
        self, db_session: AsyncSession, host_user: User
    ):
        """Files with unsupported MIME type should be rejected with HTTP 400."""
        async for client in _make_client(db_session, host_user):
            resp = await client.post(
                "/api/v1/assets/upload",
                data={"name": "Bad File", "type": "sticker"},
                files={"file": ("doc.pdf", b"fake pdf bytes", "application/pdf")},
            )

        assert resp.status_code == 400

    @pytest.mark.asyncio
    async def test_host_cannot_set_is_system_true(
        self, db_session: AsyncSession, host_user: User
    ):
        """Host must not be able to create a system asset → HTTP 403."""
        with (
            patch(
                "app.services.cloudinary_service.upload_asset_image",
                new=AsyncMock(return_value=MOCK_UPLOAD_RESULT),
            ),
            patch(
                "app.services.cloudinary_service.build_preview_url",
                return_value=MOCK_PREVIEW_URL,
            ),
        ):
            async for client in _make_client(db_session, host_user):
                with open("tests/fixtures/sample_sticker.png", "rb") as f:
                    resp = await client.post(
                        "/api/v1/assets/upload",
                        data={"name": "System Attempt", "type": "sticker", "is_system": "true"},
                        files={"file": ("sample_sticker.png", f, "image/png")},
                    )

        assert resp.status_code == 403


# ---------------------------------------------------------------------------
# T011 — US3: AI recommendations — 100% "Others"-free
# ---------------------------------------------------------------------------


class TestAIRecommendations:
    """US3 — GET /api/v1/assets/ai-recommendations"""

    @pytest.mark.asyncio
    async def test_ai_recommendations_excludes_others(
        self,
        db_session: AsyncSession,
        admin_user: User,
        system_sticker: Asset,
        others_sticker: Asset,
    ):
        """AI endpoint must NEVER return assets tagged with theme: ['Others']."""
        async for client in _make_client(db_session, admin_user):
            resp = await client.get("/api/v1/assets/ai-recommendations")

        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        for item in body["data"]["items"]:
            assert "Others" not in item["tags"]["theme"], (
                f"Asset '{item['name']}' has 'Others' theme — must be excluded from AI feed"
            )

    @pytest.mark.asyncio
    async def test_ai_recommendations_filter_by_theme(
        self,
        db_session: AsyncSession,
        admin_user: User,
        system_sticker: Asset,
    ):
        """AI endpoint with theme=birthday should return birthday assets only."""
        async for client in _make_client(db_session, admin_user):
            resp = await client.get("/api/v1/assets/ai-recommendations?theme=birthday")

        assert resp.status_code == 200
        body = resp.json()
        for item in body["data"]["items"]:
            assert "birthday" in item["tags"]["theme"]
            assert "Others" not in item["tags"]["theme"]

    @pytest.mark.asyncio
    async def test_ai_recommendations_respects_limit(
        self,
        db_session: AsyncSession,
        admin_user: User,
        system_sticker: Asset,
    ):
        """AI endpoint respects the limit query parameter."""
        async for client in _make_client(db_session, admin_user):
            resp = await client.get("/api/v1/assets/ai-recommendations?limit=1")

        assert resp.status_code == 200
        body = resp.json()
        assert len(body["data"]["items"]) <= 1


# ---------------------------------------------------------------------------
# T013 — US4: Ownership & soft delete
# ---------------------------------------------------------------------------


class TestOwnershipAndSoftDelete:
    """US4 — GET /api/v1/assets/{id} and DELETE /api/v1/assets/{id}"""

    @pytest.mark.asyncio
    async def test_get_asset_detail(
        self, db_session: AsyncSession, admin_user: User, system_sticker: Asset
    ):
        """GET /assets/{id} should return a single active asset."""
        async for client in _make_client(db_session, admin_user):
            resp = await client.get(f"/api/v1/assets/{system_sticker.id}")

        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert body["data"]["id"] == str(system_sticker.id)

    @pytest.mark.asyncio
    async def test_get_nonexistent_asset_returns_404(
        self, db_session: AsyncSession, admin_user: User
    ):
        """GET /assets/{id} for unknown id should return 404."""
        async for client in _make_client(db_session, admin_user):
            resp = await client.get(f"/api/v1/assets/{uuid.uuid4()}")

        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_admin_can_soft_delete_any_asset(
        self, db_session: AsyncSession, admin_user: User, host_sticker: Asset
    ):
        """Admin can soft-delete any asset regardless of ownership."""
        async for client in _make_client(db_session, admin_user):
            resp = await client.delete(f"/api/v1/assets/{host_sticker.id}")

        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True

        # Verify is_active is now False
        await db_session.refresh(host_sticker)
        assert host_sticker.is_active is False

    @pytest.mark.asyncio
    async def test_host_can_soft_delete_own_asset(
        self, db_session: AsyncSession, host_user: User, host_sticker: Asset
    ):
        """Host can soft-delete their own asset."""
        async for client in _make_client(db_session, host_user):
            resp = await client.delete(f"/api/v1/assets/{host_sticker.id}")

        assert resp.status_code == 200
        await db_session.refresh(host_sticker)
        assert host_sticker.is_active is False

    @pytest.mark.asyncio
    async def test_host_cannot_delete_other_hosts_asset(
        self,
        db_session: AsyncSession,
        another_host_user: User,
        host_sticker: Asset,
    ):
        """Host must not be able to delete another host's asset → HTTP 403."""
        async for client in _make_client(db_session, another_host_user):
            resp = await client.delete(f"/api/v1/assets/{host_sticker.id}")

        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_soft_deleted_asset_not_in_list(
        self, db_session: AsyncSession, admin_user: User, host_sticker: Asset
    ):
        """Soft-deleted asset must not appear in the browse list."""
        # Soft delete first
        async for client in _make_client(db_session, admin_user):
            await client.delete(f"/api/v1/assets/{host_sticker.id}")

        # Then verify it is not in list results
        async for client in _make_client(db_session, admin_user):
            resp = await client.get("/api/v1/assets")

        ids = [item["id"] for item in resp.json()["data"]["items"]]
        assert str(host_sticker.id) not in ids
