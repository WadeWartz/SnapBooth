"""
Async wrapper around the synchronous Cloudinary SDK.

All blocking SDK calls are offloaded to a thread pool via asyncio.to_thread()
to avoid blocking FastAPI's async event loop.
"""

import asyncio
import re
from typing import Optional

try:
    import cloudinary
    import cloudinary.uploader
    import cloudinary.api
    _HAS_CLOUDINARY = True
except ImportError:  # pragma: no cover - fallback when SDK is not installed locally
    cloudinary = None  # type: ignore[assignment]
    _HAS_CLOUDINARY = False

from app.core.config import settings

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
