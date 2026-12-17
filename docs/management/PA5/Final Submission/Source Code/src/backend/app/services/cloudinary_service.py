"""
Async wrapper around the synchronous Cloudinary SDK.

All blocking SDK calls are offloaded to a thread pool via asyncio.to_thread()
to avoid blocking FastAPI's async event loop.
"""

import asyncio
import re
from dataclasses import dataclass
from typing import Optional
from urllib.parse import unquote, urlsplit

import httpx

try:
    import cloudinary
    import cloudinary.uploader
    import cloudinary.api
    _HAS_CLOUDINARY = True
except ImportError:  # pragma: no cover - fallback when SDK is not installed locally
    cloudinary = None  # type: ignore[assignment]
    _HAS_CLOUDINARY = False

from app.core.config import settings


class PhotoUploadError(RuntimeError):
    """Cloudinary rejected or failed to upload a finalized guest photo."""


class MediaFetchError(RuntimeError):
    """A source image could not be safely retrieved from Cloudinary."""

    def __init__(self, code: str, *, retryable: bool = False) -> None:
        super().__init__(code)
        self.code = code
        self.retryable = retryable


class MediaCapacityError(RuntimeError):
    """A source image exceeded its configured in-memory byte ceiling."""


@dataclass(frozen=True)
class DownloadedMedia:
    content: bytes
    content_type: str


_DOWNLOAD_MEDIA_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
}
_CLOUDINARY_TRANSFORM_PREFIX = re.compile(
    r"^(?:a|b|bo|c|co|cs|dpr|e|f|fl|g|h|l|o|q|r|t|u|w|x|y|z)_"
)


def validate_original_cloudinary_url(url: str, cloud_name: str) -> None:
    """Reject non-Cloudinary, transformed, or path-ambiguous media URLs."""
    try:
        parsed = urlsplit(url)
        port = parsed.port
    except ValueError as exc:
        raise MediaFetchError("invalid_media_url") from exc

    if (
        parsed.scheme != "https"
        or parsed.hostname != "res.cloudinary.com"
        or parsed.username is not None
        or parsed.password is not None
        or port is not None
        or parsed.query
        or parsed.fragment
        or not cloud_name
    ):
        raise MediaFetchError("invalid_media_url")

    path = unquote(parsed.path)
    prefix = f"/{cloud_name}/image/upload/"
    if not path.startswith(prefix) or "\\" in path:
        raise MediaFetchError("invalid_media_url")

    parts = path[len(prefix) :].split("/")
    if parts and re.fullmatch(r"v\d+", parts[0]):
        parts = parts[1:]
    if (
        not parts
        or any(part in {"", ".", ".."} for part in parts)
        or any(_CLOUDINARY_TRANSFORM_PREFIX.match(part) for part in parts[:-1])
    ):
        raise MediaFetchError("invalid_media_url")


async def fetch_original_media(
    client: httpx.AsyncClient,
    url: str,
    *,
    cloud_name: str,
    max_bytes: int,
    timeout: httpx.Timeout,
) -> DownloadedMedia:
    """Fetch one validated Cloudinary original without following redirects."""
    validate_original_cloudinary_url(url, cloud_name)
    if max_bytes <= 0:
        raise MediaCapacityError("source_limit_unavailable")

    try:
        async with client.stream(
            "GET",
            url,
            follow_redirects=False,
            timeout=timeout,
        ) as response:
            if response.status_code != 200:
                raise MediaFetchError(
                    "source_unavailable",
                    retryable=(
                        response.status_code == 429
                        or response.status_code >= 500
                    ),
                )

            content_type = response.headers.get("content-type", "").split(
                ";", 1
            )[0].strip().lower()
            if content_type not in _DOWNLOAD_MEDIA_TYPES:
                raise MediaFetchError("invalid_media_type")

            declared_length = response.headers.get("content-length")
            if declared_length is not None:
                try:
                    expected_length = int(declared_length)
                except ValueError as exc:
                    raise MediaFetchError("invalid_content_length") from exc
                if expected_length < 0:
                    raise MediaFetchError("invalid_content_length")
                if expected_length > max_bytes:
                    raise MediaCapacityError("source_size_exceeded")
            else:
                expected_length = None

            chunks: list[bytes] = []
            received = 0
            async for chunk in response.aiter_bytes():
                received += len(chunk)
                if received > max_bytes:
                    raise MediaCapacityError("source_size_exceeded")
                chunks.append(chunk)

            if expected_length is not None and received != expected_length:
                raise MediaFetchError("incomplete_source")
            return DownloadedMedia(
                content=b"".join(chunks),
                content_type=content_type,
            )
    except httpx.TimeoutException:
        raise
    except httpx.TransportError:
        raise


def _photo_storage_configuration_error() -> Optional[str]:
    """Return a safe configuration error when required Cloudinary values are absent or sample values."""
    placeholders = {
        "CLOUDINARY_CLOUD_NAME": {"your_cloud_name", "demo"},
        "CLOUDINARY_API_KEY": {"your_api_key"},
        "CLOUDINARY_API_SECRET": {"your_api_secret"},
    }
    values = {
        "CLOUDINARY_CLOUD_NAME": settings.CLOUDINARY_CLOUD_NAME,
        "CLOUDINARY_API_KEY": settings.CLOUDINARY_API_KEY,
        "CLOUDINARY_API_SECRET": settings.CLOUDINARY_API_SECRET,
    }
    if not _HAS_CLOUDINARY:
        return "Cloudinary SDK is unavailable."
    for name, value in values.items():
        if not value or value.strip().casefold() in placeholders[name]:
            return (
                "Photo storage is not configured with real Cloudinary credentials. "
                "Set CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, and "
                "CLOUDINARY_API_SECRET in the backend environment."
            )
    return None


# ---------------------------------------------------------------------------
# SDK initialisation — executed once at module import time.
# ---------------------------------------------------------------------------

def _init_cloudinary() -> None:
    """Configure the Cloudinary SDK from application settings."""
    if not _HAS_CLOUDINARY:
        return
    cloudinary.config(
        cloud_name=settings.CLOUDINARY_CLOUD_NAME,
        api_key=settings.CLOUDINARY_API_KEY,
        api_secret=settings.CLOUDINARY_API_SECRET,
        secure=True,
    )


_init_cloudinary()


# ---------------------------------------------------------------------------
# Public async helpers
# ---------------------------------------------------------------------------


async def upload_asset_image(
    file_bytes: bytes,
    public_id: str,
    folder: str = "snapbooth/assets",
) -> dict:
    """
    Upload raw image bytes to Cloudinary asynchronously.

    Args:
        file_bytes: Raw bytes of the image file.
        public_id:  Desired Cloudinary public_id (without folder prefix).
        folder:     Cloudinary folder path.

    Returns:
        Cloudinary upload result dict containing at minimum:
        ``secure_url``, ``public_id``, ``resource_type``.
    """
    if not _HAS_CLOUDINARY or not settings.CLOUDINARY_CLOUD_NAME:
        cloud_name = settings.CLOUDINARY_CLOUD_NAME or "snapbooth"
        full_public_id = f"{folder}/{public_id}" if folder else public_id
        return {
            "secure_url": f"https://res.cloudinary.com/{cloud_name}/image/upload/{full_public_id}.png",
            "public_id": full_public_id,
            "resource_type": "image",
        }

    result = await asyncio.to_thread(
        cloudinary.uploader.upload,
        file_bytes,
        public_id=public_id,
        folder=folder,
        resource_type="image",
        overwrite=True,
        invalidate=True,
    )
    return result


async def upload_photo_image(file_bytes: bytes, public_id: str) -> dict:
    """Upload a finalized guest photo; unlike asset mocks, this requires real storage."""
    configuration_error = _photo_storage_configuration_error()
    if configuration_error:
        raise RuntimeError(configuration_error)

    try:
        return await asyncio.to_thread(
            cloudinary.uploader.upload,
            file_bytes,
            public_id=public_id,
            folder="snapbooth/photos",
            resource_type="image",
            overwrite=False,
            unique_filename=False,
        )
    except cloudinary.exceptions.Error as exc:
        raise PhotoUploadError("Cloudinary photo upload failed.") from exc


async def delete_asset_image(public_id: str) -> dict:
    """
    Delete an image from Cloudinary asynchronously.

    Args:
        public_id: The full Cloudinary public_id (including folder prefix).

    Returns:
        Cloudinary destroy result dict (``{"result": "ok"}`` on success).
    """
    result = await asyncio.to_thread(
        cloudinary.uploader.destroy,
        public_id,
        resource_type="image",
        invalidate=True,
    )
    return result


def build_preview_url(file_url: str) -> str:
    """
    Derive a 160×160 thumbnail URL from a full-size Cloudinary URL by injecting
    transformation parameters into the existing URL path.

    Transformation applied: ``c_fit,w_160,h_160,f_auto,q_auto``

    If the URL cannot be parsed as a Cloudinary URL the original URL is
    returned unchanged so callers never receive an empty string.

    Args:
        file_url: The original Cloudinary secure_url.

    Returns:
        A new URL with thumbnail transformations applied.
    """
    # Match the upload segment in a Cloudinary URL and inject transforms.
    # Pattern: .../upload/<optional-version>/<rest>
    pattern = r"(https://res\.cloudinary\.com/[^/]+/image/upload/)(/v\d+/)?(.*)"
    match = re.match(pattern, file_url)

    if match:
        base = match.group(1)        # e.g. https://res.cloudinary.com/demo/image/upload/
        version = match.group(2) or ""  # e.g. /v1234567890/  (may be absent)
        path = match.group(3)        # e.g. snapbooth/assets/abc123.png
        transforms = "c_fit,w_160,h_160,f_auto,q_auto"
        return f"{base}{transforms}/{version}{path}"

    # Fallback: return original URL if pattern does not match.
    return file_url
