"""
Unit & Integration tests for Backend AI Concept Advisor (UC09 / 009-ai-concept-advisor).

Covers:
- US1: Natural-language Vietnamese/English recommendations, ranking, taxonomy, validation (422)
- US2: Strict 100% exclusion of "Others" and inactive assets (BR-09.1)
- US3: Single-shot TTL cache, /ai/refine with zero AI calls (BR-09.2), and Host/Event asset scoping (FR-012)
- US4: Resilient fallback on Groq timeout, HTTP 500, malformed JSON, unconfigured key, and zero-match prompts
"""

from __future__ import annotations

from unittest.mock import AsyncMock

import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.asset import Asset
from app.schemas.ai import ExtractedConceptTags
from app.services import ai_service


@pytest.fixture(autouse=True)
def _reset_ai_cache():
    """Ensure every test starts with a clean in-memory prompt cache."""
    ai_service.clear_prompt_cache()
    yield
    ai_service.clear_prompt_cache()


async def _seed_test_catalog(db: AsyncSession) -> list[Asset]:
    assets = [
        Asset(
            name="Grad Cap Top Match",
            public_id="test/grad_cap",
            type="sticker",
            file_url="https://res.cloudinary.com/demo/image/upload/grad_cap.png",
            preview_url="https://res.cloudinary.com/demo/image/upload/grad_cap_thumb.png",
            tags={"theme": ["graduation"], "mood": ["fun", "youth"], "color": ["bright"]},
            is_system=True,
            is_active=True,
        ),
        Asset(
            name="Grad Yearbook Frame",
            public_id="test/grad_frame",
            type="frame",
            file_url="https://res.cloudinary.com/demo/image/upload/grad_frame.png",
            preview_url="https://res.cloudinary.com/demo/image/upload/grad_frame_thumb.png",
            tags={"theme": ["graduation"], "mood": ["classic"], "color": ["white"]},
            is_system=True,
            is_active=True,
        ),
        Asset(
            name="Vintage Wedding Frame",
            public_id="test/wedding_frame",
            type="frame",
            file_url="https://res.cloudinary.com/demo/image/upload/wedding_frame.png",
            preview_url="https://res.cloudinary.com/demo/image/upload/wedding_frame_thumb.png",
            tags={"theme": ["wedding", "retro"], "mood": ["romantic", "vintage"], "color": ["warm"]},
            is_system=True,
            is_active=True,
        ),
        Asset(
            name="Retro Cassette Sticker",
            public_id="test/retro_cassette",
            type="sticker",
            file_url="https://res.cloudinary.com/demo/image/upload/retro_cassette.png",
            preview_url="https://res.cloudinary.com/demo/image/upload/retro_cassette_thumb.png",
            tags={"theme": ["retro"], "mood": ["vintage", "fun"], "color": ["neon"]},
            is_system=True,
            is_active=True,
        ),
        Asset(
            name="General Party Balloons",
            public_id="test/party_balloons",
            type="sticker",
            file_url="https://res.cloudinary.com/demo/image/upload/party_balloons.png",
            preview_url="https://res.cloudinary.com/demo/image/upload/party_balloons_thumb.png",
            tags={"theme": ["party", "birthday"], "mood": ["fun"], "color": ["bright"]},
            is_system=True,
            is_active=True,
        ),
        # Prohibited / Excluded assets (BR-09.1)
        Asset(
            name="Others Uppercase Sticker",
            public_id="test/others_upper",
            type="sticker",
            file_url="https://res.cloudinary.com/demo/image/upload/others_upper.png",
            preview_url="https://res.cloudinary.com/demo/image/upload/others_upper_thumb.png",
            tags={"theme": ["Others"], "mood": ["fun", "youth"], "color": ["bright"]},
            is_system=True,
            is_active=True,
        ),
        Asset(
            name="Others Lowercase Mixed Sticker",
            public_id="test/others_lower",
            type="sticker",
            file_url="https://res.cloudinary.com/demo/image/upload/others_lower.png",
            preview_url="https://res.cloudinary.com/demo/image/upload/others_lower_thumb.png",
            tags={"theme": ["graduation", "others"], "mood": ["fun"], "color": ["bright"]},
            is_system=True,
            is_active=True,
        ),
        Asset(
            name="Empty Theme Sticker",
            public_id="test/empty_theme",
            type="sticker",
            file_url="https://res.cloudinary.com/demo/image/upload/empty_theme.png",
            preview_url="https://res.cloudinary.com/demo/image/upload/empty_theme_thumb.png",
            tags={"theme": [], "mood": ["fun"], "color": ["bright"]},
            is_system=True,
            is_active=True,
        ),
        Asset(
            name="Soft Deleted Grad Sticker",
            public_id="test/inactive_grad",
            type="sticker",
            file_url="https://res.cloudinary.com/demo/image/upload/inactive_grad.png",
            preview_url="https://res.cloudinary.com/demo/image/upload/inactive_grad_thumb.png",
            tags={"theme": ["graduation"], "mood": ["fun", "youth"], "color": ["bright"]},
            is_system=True,
            is_active=False,
        ),
    ]
    db.add_all(assets)
    await db.flush()
    return assets


# ===========================================================================
# US1: Natural-language concept recommendations & input validation
# ===========================================================================


@pytest.mark.asyncio
async def test_recommend_vietnamese_prompt_ranked_by_score(
    async_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
):
    await _seed_test_catalog(db_session)

    mock_extract = AsyncMock(
        return_value=ExtractedConceptTags(
            theme=["graduation"],
            mood=["fun", "youth"],
            color=["bright"],
        )
    )
    monkeypatch.setattr(ai_service, "extract_tags_with_groq", mock_extract)

    resp = await async_client.post(
        "/api/v1/ai/recommend",
        json={"prompt": "Tiệc kỷ yếu tốt nghiệp đại học vui vẻ trẻ trung", "limit": 10},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True

    data = body["data"]
    assert data["fallback_used"] is False
    assert data["fallback_reason"] is None
    assert data["extracted_tags"]["theme"] == ["graduation"]
    assert data["total"] == len(data["items"])
    assert data["total"] >= 2

    # Grad Cap Top Match scores 3 (theme) + 2 + 2 (moods) + 1 (color) = 8
    assert data["items"][0]["name"] == "Grad Cap Top Match"
    assert data["items"][0]["match_score"] == 8
    scores = [item["match_score"] for item in data["items"]]
    assert scores == sorted(scores, reverse=True)


@pytest.mark.asyncio
async def test_recommend_english_prompt_and_asset_type_filter(
    async_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
):
    await _seed_test_catalog(db_session)

    mock_extract = AsyncMock(
        return_value=ExtractedConceptTags(
            theme=["wedding", "retro"],
            mood=["romantic", "vintage"],
            color=["warm"],
        )
    )
    monkeypatch.setattr(ai_service, "extract_tags_with_groq", mock_extract)

    resp = await async_client.post(
        "/api/v1/ai/recommend",
        json={
            "prompt": "Outdoor vintage romantic wedding",
            "asset_types": ["frame"],
            "limit": 10,
        },
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["total"] >= 1
    assert all(item["type"] == "frame" for item in data["items"])
    assert data["items"][0]["name"] == "Vintage Wedding Frame"


@pytest.mark.asyncio
async def test_get_advisor_taxonomy_and_quick_chips(async_client: AsyncClient):
    resp = await async_client.get("/api/v1/ai/tags")
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    data = body["data"]
    assert "graduation" in data["themes"]
    assert "wedding" in data["themes"]
    assert "others" not in [t.lower() for t in data["themes"]]
    assert len(data["quick_chips"]) >= 4


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "bad_payload",
    [
        {"prompt": ""},
        {"prompt": "     "},
        {"prompt": "a" * 301},
        {"prompt": "Wedding", "limit": 0},
        {"prompt": "Wedding", "limit": 51},
        {"prompt": "Wedding", "asset_types": ["video"]},
    ],
)
async def test_recommend_validation_errors(
    async_client: AsyncClient,
    bad_payload: dict,
):
    resp = await async_client.post("/api/v1/ai/recommend", json=bad_payload)
    assert resp.status_code == 422
    body = resp.json()
    assert body["success"] is False
    assert isinstance(body["message"], str) and body["message"]


# ===========================================================================
# US2: Strict 100% exclusion of "Others" and inactive assets (BR-09.1)
# ===========================================================================


@pytest.mark.asyncio
async def test_strictly_excludes_others_and_inactive_assets(
    async_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
):
    await _seed_test_catalog(db_session)

    # Even if raw extraction attempts to include "Others", normalization strips it
    # and asset filtering excludes all Others / empty-theme / inactive rows.
    mock_extract = AsyncMock(
        return_value=ai_service.normalize_extracted_tags(
            {"theme": ["Others", "graduation"], "mood": ["fun", "youth"], "color": ["bright"]}
        )
    )
    monkeypatch.setattr(ai_service, "extract_tags_with_groq", mock_extract)

    resp = await async_client.post(
        "/api/v1/ai/recommend",
        json={"prompt": "other khác graduation fun", "limit": 50},
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "others" not in [t.lower() for t in data["extracted_tags"]["theme"]]

    returned_names = {item["name"] for item in data["items"]}
    assert "Others Uppercase Sticker" not in returned_names
    assert "Others Lowercase Mixed Sticker" not in returned_names
    assert "Empty Theme Sticker" not in returned_names
    assert "Soft Deleted Grad Sticker" not in returned_names

    for item in data["items"]:
        assert item["is_active"] is True
        themes_lower = [t.lower() for t in item["tags"]["theme"]]
        assert "others" not in themes_lower


@pytest.mark.asyncio
async def test_catalog_only_others_returns_empty_safely(
    async_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
):
    db_session.add(
        Asset(
            name="Only Others Asset",
            public_id="test/only_others",
            type="sticker",
            file_url="https://res.cloudinary.com/demo/image/upload/only_others.png",
            preview_url=None,
            tags={"theme": ["Others"], "mood": ["fun"], "color": ["bright"]},
            is_system=True,
            is_active=True,
        )
    )
    await db_session.flush()

    mock_extract = AsyncMock(
        return_value=ExtractedConceptTags(theme=["party"], mood=["fun"], color=[])
    )
    monkeypatch.setattr(ai_service, "extract_tags_with_groq", mock_extract)

    resp = await async_client.post(
        "/api/v1/ai/recommend",
        json={"prompt": "Tiệc sinh nhật vui vẻ", "limit": 10},
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["items"] == []
    assert data["total"] == 0


# ===========================================================================
# US3: Single-shot caching, /ai/refine zero AI calls & Host/Event scoping
# ===========================================================================


@pytest.mark.asyncio
async def test_single_shot_cache_reuses_extraction_for_repeated_prompt(
    async_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
):
    await _seed_test_catalog(db_session)

    mock_extract = AsyncMock(
        return_value=ExtractedConceptTags(theme=["graduation"], mood=["youth"], color=[])
    )
    monkeypatch.setattr(ai_service, "extract_tags_with_groq", mock_extract)

    r1 = await async_client.post("/api/v1/ai/recommend", json={"prompt": "Tiệc kỷ yếu vui vẻ"})
    r2 = await async_client.post("/api/v1/ai/recommend", json={"prompt": "  tiệc kỷ yếu vui vẻ  "})

    assert r1.status_code == 200
    assert r2.status_code == 200
    assert mock_extract.await_count == 1


@pytest.mark.asyncio
async def test_refine_by_tags_zero_ai_calls(
    async_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
):
    await _seed_test_catalog(db_session)

    def _forbid_groq(*args, **kwargs):
        raise AssertionError("Groq API MUST NOT be called during /ai/refine")

    monkeypatch.setattr(ai_service, "extract_tags_with_groq", _forbid_groq)

    resp = await async_client.get(
        "/api/v1/ai/refine",
        params={"theme": ["retro", "Others"], "asset_types": ["sticker"], "limit": 10},
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["extracted_tags"]["theme"] == ["retro"]
    assert data["total"] == 1
    assert data["items"][0]["name"] == "Retro Cassette Sticker"
    assert data["items"][0]["type"] == "sticker"


@pytest.mark.asyncio
async def test_private_host_asset_scoping(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    monkeypatch: pytest.MonkeyPatch,
):
    await _seed_test_catalog(db_session)

    host = authorization_principals["host"]
    other_host = authorization_principals["other_host"]

    db_session.add_all(
        [
            Asset(
                name="Host A Custom Grad Logo",
                public_id="custom/host_a_grad",
                type="sticker",
                file_url="https://res.cloudinary.com/demo/image/upload/host_a.png",
                preview_url=None,
                tags={"theme": ["graduation"], "mood": ["youth"], "color": ["gold"]},
                is_system=False,
                is_active=True,
                created_by=host.id,
            ),
            Asset(
                name="Host B Secret Grad Logo",
                public_id="custom/host_b_grad",
                type="sticker",
                file_url="https://res.cloudinary.com/demo/image/upload/host_b.png",
                preview_url=None,
                tags={"theme": ["graduation"], "mood": ["youth"], "color": ["gold"]},
                is_system=False,
                is_active=True,
                created_by=other_host.id,
            ),
        ]
    )
    await db_session.flush()

    mock_extract = AsyncMock(
        return_value=ExtractedConceptTags(theme=["graduation"], mood=["youth"], color=["gold"])
    )
    monkeypatch.setattr(ai_service, "extract_tags_with_groq", mock_extract)

    # 1. Anonymous user sees all active non-Others assets (system + host-created)
    r_anon = await async_client.post("/api/v1/ai/recommend", json={"prompt": "Graduation gala"})
    anon_names = {i["name"] for i in r_anon.json()["data"]["items"]}
    assert "Host A Custom Grad Logo" in anon_names
    assert "Host B Secret Grad Logo" in anon_names

    # 2. Guest of Host A's event sees both Host A and Host B active non-Others assets
    r_guest_a = await async_client.post(
        "/api/v1/ai/recommend",
        json={"prompt": "Graduation gala"},
        headers={"Authorization": f"Bearer {authorization_principals['guest_token']}"},
    )
    guest_a_names = {i["name"] for i in r_guest_a.json()["data"]["items"]}
    assert "Host A Custom Grad Logo" in guest_a_names
    assert "Host B Secret Grad Logo" in guest_a_names

    # 3. Guest of Host B's event sees both Host B and Host A active non-Others assets
    r_guest_b = await async_client.post(
        "/api/v1/ai/recommend",
        json={"prompt": "Graduation gala"},
        headers={"Authorization": f"Bearer {authorization_principals['other_guest_token']}"},
    )
    guest_b_names = {i["name"] for i in r_guest_b.json()["data"]["items"]}
    assert "Host B Secret Grad Logo" in guest_b_names
    assert "Host A Custom Grad Logo" in guest_b_names

    # 4. Host A directly sees all active non-Others assets matching manual library
    r_host_a = await async_client.post(
        "/api/v1/ai/recommend",
        json={"prompt": "Graduation gala"},
        headers={"Authorization": f"Bearer {authorization_principals['host_token']}"},
    )
    host_a_names = {i["name"] for i in r_host_a.json()["data"]["items"]}
    assert "Host A Custom Grad Logo" in host_a_names
    assert "Host B Secret Grad Logo" in host_a_names


# ===========================================================================
# US4: Graceful fallback on timeout, HTTP error, malformed JSON, unconfigured, zero-match
# ===========================================================================


@pytest.mark.asyncio
async def test_fallback_on_groq_timeout(
    async_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
):
    await _seed_test_catalog(db_session)

    mock_extract = AsyncMock(side_effect=httpx.ReadTimeout("Groq timeout"))
    monkeypatch.setattr(ai_service, "extract_tags_with_groq", mock_extract)

    resp = await async_client.post(
        "/api/v1/ai/recommend",
        json={"prompt": "Tiệc kỷ yếu tốt nghiệp vui vẻ", "limit": 10},
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["fallback_used"] is True
    assert data["fallback_reason"] == "ai_timeout"
    assert "graduation" in data["extracted_tags"]["theme"]
    assert data["total"] >= 1
    assert all("others" not in [t.lower() for t in i["tags"]["theme"]] for i in data["items"])


@pytest.mark.asyncio
async def test_fallback_on_groq_http_error_and_malformed_json(
    async_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
):
    await _seed_test_catalog(db_session)

    # HTTP 503 error
    req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    res_503 = httpx.Response(503, request=req)
    monkeypatch.setattr(
        ai_service,
        "extract_tags_with_groq",
        AsyncMock(side_effect=httpx.HTTPStatusError("Unavailable", request=req, response=res_503)),
    )

    resp1 = await async_client.post(
        "/api/v1/ai/recommend",
        json={"prompt": "Retro 90s party", "limit": 10},
    )
    assert resp1.status_code == 200
    d1 = resp1.json()["data"]
    assert d1["fallback_used"] is True
    assert d1["fallback_reason"] == "ai_error"
    assert d1["total"] >= 1

    # Malformed response ValueError
    ai_service.clear_prompt_cache()
    monkeypatch.setattr(
        ai_service,
        "extract_tags_with_groq",
        AsyncMock(side_effect=ValueError("Malformed JSON")),
    )
    resp2 = await async_client.post(
        "/api/v1/ai/recommend",
        json={"prompt": "Đám cưới lãng mạn", "limit": 10},
    )
    assert resp2.status_code == 200
    d2 = resp2.json()["data"]
    assert d2["fallback_used"] is True
    assert d2["fallback_reason"] == "ai_error"
    assert d2["total"] >= 1
    assert all("others" not in [t.lower() for t in i["tags"]["theme"]] for i in d2["items"])


@pytest.mark.asyncio
async def test_fallback_when_groq_key_unconfigured(
    async_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
):
    await _seed_test_catalog(db_session)
    monkeypatch.setattr(settings, "GROQ_API_KEY", "")

    resp = await async_client.post(
        "/api/v1/ai/recommend",
        json={"prompt": "Tiệc sinh nhật dễ thương", "limit": 10},
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["fallback_used"] is True
    assert data["fallback_reason"] == "ai_unconfigured"
    assert "birthday" in data["extracted_tags"]["theme"]
    assert data["total"] >= 1
    assert all("others" not in [t.lower() for t in i["tags"]["theme"]] for i in data["items"])


@pytest.mark.asyncio
async def test_fallback_on_unconventional_prompt_no_direct_match(
    async_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
):
    await _seed_test_catalog(db_session)

    mock_extract = AsyncMock(return_value=ExtractedConceptTags(theme=[], mood=[], color=[]))
    monkeypatch.setattr(ai_service, "extract_tags_with_groq", mock_extract)

    resp = await async_client.post(
        "/api/v1/ai/recommend",
        json={"prompt": "xyz12345 không liên quan gì hết", "limit": 5},
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["fallback_used"] is True
    assert data["fallback_reason"] == "no_direct_match"
    assert data["total"] >= 1
    # Party celebration assets prioritized first in general fallback
    assert data["items"][0]["name"] == "General Party Balloons"
    assert all("others" not in [t.lower() for t in i["tags"]["theme"]] for i in data["items"])


@pytest.mark.asyncio
async def test_seed_assets_idempotent_and_satisfies_sc005(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
):
    """Verify scripts/seed_data.seed_assets is idempotent and covers core themes (>= 3 matches)."""
    from sqlalchemy import select
    from scripts.seed_data import seed_assets

    admin_user = authorization_principals["admin"]
    await seed_assets(db_session, admin_user)
    await db_session.flush()
    first_count = len((await db_session.execute(select(Asset))).scalars().all())

    # Running a second time must not duplicate records
    await seed_assets(db_session, admin_user)
    await db_session.flush()
    second_count = len((await db_session.execute(select(Asset))).scalars().all())
    assert second_count == first_count
    assert first_count >= 18

    # Verify SC-005 across common event themes via /ai/refine (zero AI calls, 0% Others)
    for theme in ("wedding", "graduation", "birthday", "retro", "tet", "party"):
        resp = await async_client.get("/api/v1/ai/refine", params={"theme": [theme], "limit": 20})
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["total"] >= 3, f"Expected >= 3 seeded assets for theme '{theme}'"
        assert all(
            "others" not in [t.lower() for t in item["tags"]["theme"]]
            for item in data["items"]
        )
