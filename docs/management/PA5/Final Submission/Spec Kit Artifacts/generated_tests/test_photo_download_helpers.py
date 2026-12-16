import httpx
import pytest

from app.services.cloudinary_service import (
    MediaCapacityError,
    MediaFetchError,
    fetch_original_media,
)

CLOUDINARY_URL = (
    "https://res.cloudinary.com/test-cloud/image/upload/"
    "v1234567890/snapbooth/photos/photo.png"
)


@pytest.mark.asyncio
@pytest.mark.parametrize("image_format", ["JPEG", "PNG", "WEBP"])
async def test_fetch_original_media_preserves_chunked_image_bytes(
    image_format: str,
    image_bytes_factory,
    media_transport_factory,
):
    original = image_bytes_factory(image_format)
    transport = media_transport_factory(
        image_format=image_format,
        body=original,
        chunk_size=3,
    )
    async with httpx.AsyncClient(transport=transport, timeout=None) as client:
        media = await fetch_original_media(
            client,
            CLOUDINARY_URL,
            cloud_name="test-cloud",
            max_bytes=1024 * 1024,
            timeout=httpx.Timeout(1),
        )

    assert media.content == original
    assert media.content_type == f"image/{image_format.lower()}"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "url",
    [
        "http://res.cloudinary.com/test-cloud/image/upload/photo.png",
        "https://example.test/test-cloud/image/upload/photo.png",
        "https://res.cloudinary.com/other-cloud/image/upload/photo.png",
        "https://res.cloudinary.com/test-cloud/image/upload/"
        "c_fill,w_100/photo.png",
    ],
)
async def test_fetch_original_media_rejects_untrusted_or_transformed_urls(url: str):
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request: None)) as client:
        with pytest.raises(MediaFetchError):
            await fetch_original_media(
                client,
                url,
                cloud_name="test-cloud",
                max_bytes=1024,
                timeout=httpx.Timeout(1),
            )


@pytest.mark.asyncio
async def test_fetch_original_media_rejects_declared_length_mismatch(
    media_transport_factory,
):
    transport = media_transport_factory(declared_length=100)
    async with httpx.AsyncClient(transport=transport, timeout=None) as client:
        with pytest.raises(MediaFetchError):
            await fetch_original_media(
                client,
                CLOUDINARY_URL,
                cloud_name="test-cloud",
                max_bytes=1024,
                timeout=httpx.Timeout(1),
            )


@pytest.mark.asyncio
async def test_fetch_original_media_rejects_oversized_source(
    image_bytes_factory,
    media_transport_factory,
):
    content = image_bytes_factory()
    transport = media_transport_factory(body=content)
    async with httpx.AsyncClient(transport=transport, timeout=None) as client:
        with pytest.raises(MediaCapacityError):
            await fetch_original_media(
                client,
                CLOUDINARY_URL,
                cloud_name="test-cloud",
                max_bytes=len(content) - 1,
                timeout=httpx.Timeout(1),
            )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status_code", "retryable"),
    [(404, False), (429, True), (503, True)],
)
async def test_fetch_original_media_classifies_upstream_failures(
    status_code: int,
    retryable: bool,
    media_transport_factory,
):
    transport = media_transport_factory(status_code=status_code, body=b"")
    async with httpx.AsyncClient(transport=transport, timeout=None) as client:
        with pytest.raises(MediaFetchError) as error:
            await fetch_original_media(
                client,
                CLOUDINARY_URL,
                cloud_name="test-cloud",
                max_bytes=1024,
                timeout=httpx.Timeout(1),
            )

    assert error.value.retryable is retryable
