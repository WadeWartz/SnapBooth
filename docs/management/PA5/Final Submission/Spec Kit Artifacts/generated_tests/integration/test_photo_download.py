from io import BytesIO
import uuid

import httpx
import pytest
from PIL import Image
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.models.photo import Photo


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _photo(event: Event, guest_session_id: uuid.UUID) -> Photo:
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
        thumbnail_url=(
            "https://res.cloudinary.com/test-cloud/image/upload/"
            "c_fill,w_100/thumbnail.png"
        ),
        layout_type="single",
        status="approved",
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("image_format", "content_type"),
    [("JPEG", "image/jpeg"), ("PNG", "image/png"), ("WEBP", "image/webp")],
)
async def test_individual_download_preserves_original_media(
    image_format: str,
    content_type: str,
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
    image_bytes_factory,
    media_transport_factory,
):
    principals = authorization_principals
    photo = _photo(principals["event"], principals["guest"].id)
    photo_id = photo.id
    provider_url = photo.image_url
    db_session.add(photo)
    await db_session.commit()

    original = image_bytes_factory(image_format)
    old_client = download_runtime.media_client
    media_client = httpx.AsyncClient(
        transport=media_transport_factory(
            image_format=image_format,
            body=original,
            chunk_size=3,
        ),
        timeout=None,
    )
    download_runtime.media_client = media_client
    try:
        response = await async_client.get(
            f"/api/v1/photos/{photo_id}/download",
            headers=_auth(principals["guest_token"]),
        )
    finally:
        download_runtime.media_client = old_client
        await media_client.aclose()

    assert response.status_code == 200
    assert response.content == original
    assert response.headers["content-type"] == content_type
    assert response.headers["content-disposition"].endswith(
        f"snapbooth_photo_{photo_id}.{image_format.lower() if image_format != 'JPEG' else 'jpg'}\""
    )
    assert response.headers["content-length"] == str(len(original))
    with Image.open(BytesIO(response.content)) as downloaded:
        assert downloaded.format == image_format
        assert downloaded.size == (3, 2)
    assert provider_url not in response.text


@pytest.mark.asyncio
@pytest.mark.parametrize("status_code", [429, 503])
async def test_upstream_http_failures_are_retried_and_sanitized(
    status_code: int,
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
    media_transport_factory,
):
    principals = authorization_principals
    photo = _photo(principals["event"], principals["guest"].id)
    photo_id = photo.id
    provider_url = photo.image_url
    db_session.add(photo)
    await db_session.commit()

    old_client = download_runtime.media_client
    media_client = httpx.AsyncClient(
        transport=media_transport_factory(status_code=status_code, body=b""),
        timeout=None,
    )
    download_runtime.media_client = media_client
    try:
        response = await async_client.get(
            f"/api/v1/photos/{photo_id}/download",
            headers=_auth(principals["host_token"]),
        )
    finally:
        download_runtime.media_client = old_client
        await media_client.aclose()

    assert response.status_code == 502
    assert provider_url not in response.text
    assert "snapbooth/photos" not in response.text
    assert "ReadTimeout" not in response.text


@pytest.mark.asyncio
async def test_upstream_timeout_is_sanitized(
    async_client: AsyncClient,
    db_session: AsyncSession,
    authorization_principals: dict,
    download_runtime,
    media_transport_factory,
):
    principals = authorization_principals
    photo = _photo(principals["event"], principals["guest"].id)
    photo_id = photo.id
    provider_url = photo.image_url
    db_session.add(photo)
    await db_session.commit()

    old_client = download_runtime.media_client
    media_client = httpx.AsyncClient(
        transport=media_transport_factory(
            exception=httpx.ReadTimeout("upstream timed out"),
        ),
        timeout=None,
    )
    download_runtime.media_client = media_client
    try:
        response = await async_client.get(
            f"/api/v1/photos/{photo_id}/download",
            headers=_auth(principals["host_token"]),
        )
    finally:
        download_runtime.media_client = old_client
        await media_client.aclose()

    assert response.status_code == 502
    assert provider_url not in response.text
    assert "upstream timed out" not in response.text
