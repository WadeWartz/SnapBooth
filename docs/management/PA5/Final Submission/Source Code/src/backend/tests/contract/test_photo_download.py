import uuid
from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_jwt_token
from app.models.event import Event
from app.models.guest_session import GuestSession
from app.models.photo import Photo


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _photo(
    event: Event,
    guest_session_id: uuid.UUID,
    status: str = "approved",
    *,
    deleted_at: datetime | None = None,
) -> Photo:
    photo_id = uuid.uuid4()
    return Photo(
        id=photo_id,
        event_id=event.id,
        guest_session_id=guest_session_id,
        public_id=f"snapbooth/photos/{photo_id}",
        uploader_name="Download Guest",
        image_url=(
            "https://res.cloudinary.com/test-cloud/image/upload/"
            f"v123/snapbooth/photos/{photo_id}.png"
        ),
        thumbnail_url="https://res.cloudinary.com/test-cloud/image/upload/"
        "c_fill,w_100/thumbnail.png",
        layout_type="single",
        status=status,
        status_before_hidden="approved" if status == "hidden" else None,
        deleted_at=deleted_at,
    )


@pytest.mark.asyncio
async def test_individual_download_allows_same_event_guest_and_owning_host(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
    image_bytes_factory,
):
    principals = authorization_principals
    photo = _photo(principals["event"], principals["guest"].id)
    db_session.add(photo)
    await db_session.commit()
    expected = image_bytes_factory("PNG")

    for token in (principals["guest_token"], principals["host_token"]):
        response = await async_client.get(
            f"/api/v1/photos/{photo.id}/download",
            headers=_auth(token),
        )
        assert response.status_code == 200
        assert response.content == expected
        assert response.headers["content-type"] == "image/png"
        assert response.headers["content-disposition"].endswith(
            f"snapbooth_photo_{photo.id}.png\""
        )
        assert response.headers["cache-control"] == "private, no-store"
        assert response.headers["x-content-type-options"] == "nosniff"


@pytest.mark.asyncio
@pytest.mark.parametrize("event_status", ["active", "locked", "archived"])
async def test_guest_download_respects_feature_008_readable_event_states(
    event_status: str,
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
):
    principals = authorization_principals
    event = principals["event"]
    event.status = event_status
    photo = _photo(event, principals["guest"].id)
    db_session.add(photo)
    await db_session.commit()

    response = await async_client.get(
        f"/api/v1/photos/{photo.id}/download",
        headers=_auth(principals["guest_token"]),
    )

    assert response.status_code == 200


@pytest.mark.asyncio
async def test_guest_download_denies_draft_deleted_and_cross_event_photos(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
):
    principals = authorization_principals
    event = principals["event"]
    draft_photo = _photo(event, principals["guest"].id)
    cross_event_photo = _photo(
        principals["other_event"],
        principals["other_guest"].id,
    )
    draft_photo_id = draft_photo.id
    cross_event_photo_id = cross_event_photo.id
    cross_event_photo_url = cross_event_photo.image_url
    db_session.add_all([draft_photo, cross_event_photo])
    event.status = "draft"
    await db_session.commit()

    draft = await async_client.get(
        f"/api/v1/photos/{draft_photo_id}/download",
        headers=_auth(principals["guest_token"]),
    )
    assert draft.status_code == 403
    assert draft.json()["success"] is False

    event.status = "active"
    event.deleted_at = datetime.now(timezone.utc)
    await db_session.commit()
    deleted_event = await async_client.get(
        f"/api/v1/photos/{draft_photo_id}/download",
        headers=_auth(principals["guest_token"]),
    )
    deleted_event_host = await async_client.get(
        f"/api/v1/photos/{draft_photo_id}/download",
        headers=_auth(principals["host_token"]),
    )
    assert deleted_event.status_code == 404
    assert deleted_event_host.status_code == 404
    assert deleted_event.json()["success"] is False

    event.deleted_at = None
    await db_session.commit()
    cross_event = await async_client.get(
        f"/api/v1/photos/{cross_event_photo_id}/download",
        headers=_auth(principals["guest_token"]),
    )
    assert cross_event.status_code == 403
    assert cross_event.json()["success"] is False
    assert cross_event_photo_url not in cross_event.text


@pytest.mark.asyncio
async def test_individual_download_denies_non_owner_admin_and_unapproved_photo(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
):
    principals = authorization_principals
    approved = _photo(principals["event"], principals["guest"].id)
    pending = _photo(
        principals["event"],
        principals["guest"].id,
        status="pending",
    )
    approved_id = approved.id
    pending_id = pending.id
    approved_url = approved.image_url
    db_session.add_all([approved, pending])
    await db_session.commit()

    other_host = await async_client.get(
        f"/api/v1/photos/{approved_id}/download",
        headers=_auth(principals["other_host_token"]),
    )
    admin = await async_client.get(
        f"/api/v1/photos/{approved_id}/download",
        headers=_auth(principals["admin_token"]),
    )
    unauthenticated = await async_client.get(
        f"/api/v1/photos/{approved_id}/download"
    )
    ineligible = await async_client.get(
        f"/api/v1/photos/{pending_id}/download",
        headers=_auth(principals["host_token"]),
    )

    assert other_host.status_code == 403
    assert admin.status_code == 403
    assert unauthenticated.status_code == 401
    assert ineligible.status_code == 404
    assert approved_url not in other_host.text


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("photo_status", "deleted_at"),
    [
        ("rejected", None),
        ("hidden", None),
        ("approved", datetime.now(timezone.utc)),
    ],
)
async def test_guest_and_host_cannot_download_rejected_hidden_or_deleted_photos(
    photo_status: str,
    deleted_at: datetime | None,
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
):
    principals = authorization_principals
    photo = _photo(
        principals["event"],
        principals["guest"].id,
        status=photo_status,
        deleted_at=deleted_at,
    )
    photo_id = photo.id
    provider_url = photo.image_url
    db_session.add(photo)
    await db_session.commit()

    responses = [
        await async_client.get(
            f"/api/v1/photos/{photo_id}/download",
            headers=_auth(principals["guest_token"]),
        ),
        await async_client.get(
            f"/api/v1/photos/{photo_id}/download",
            headers=_auth(principals["host_token"]),
        ),
    ]

    assert [response.status_code for response in responses] == [404, 404]
    assert all(response.json()["success"] is False for response in responses)
    assert all(provider_url not in response.text for response in responses)


@pytest.mark.asyncio
async def test_missing_and_deleted_guest_sessions_cannot_download(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
):
    principals = authorization_principals
    event = principals["event"]
    event_id = event.id
    photo = _photo(event, principals["guest"].id)
    photo_id = photo.id
    guest = principals["guest"]
    missing_guest_id = uuid.uuid4()
    missing_token = create_jwt_token(
        subject=str(missing_guest_id),
        role="guest",
        token_type="guest",
        expires_delta=timedelta(hours=1),
        extra_claims={
            "event_id": str(event_id),
            "nickname": "Missing Guest",
        },
    )
    db_session.add(photo)
    await db_session.commit()
    await db_session.delete(guest)
    await db_session.commit()

    deleted_session = await async_client.get(
        f"/api/v1/photos/{photo_id}/download",
        headers=_auth(principals["guest_token"]),
    )
    missing_session = await async_client.get(
        f"/api/v1/photos/{photo_id}/download",
        headers=_auth(missing_token),
    )

    assert deleted_session.status_code == 401
    assert missing_session.status_code == 401
    assert deleted_session.json()["success"] is False
    assert missing_session.json()["success"] is False
