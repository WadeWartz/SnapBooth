"""
Asset Management API endpoints.

Implements:
  GET  /api/v1/assets                   — Browse & filter (US1)
  POST /api/v1/assets/upload            — Upload to Cloudinary (US2)
  GET  /api/v1/assets/ai-recommendations — AI feed, excludes "Others" (US3)
  GET  /api/v1/assets/{id}             — Asset detail (US4)
  DELETE /api/v1/assets/{id}           — Soft delete (US4)
"""

import json
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_host
from app.core.responses import error_response, success_response
from app.db.session import get_db
from app.models.asset import Asset
from app.models.user import User
from app.schemas.asset import AssetItemResponse, AssetListResponse, AssetTags
from app.services import cloudinary_service

router = APIRouter()

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

ALLOWED_MIME_TYPES = {"image/png", "image/svg+xml", "image/webp", "image/jpeg"}
MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


# ---------------------------------------------------------------------------
# Helper: convert ORM Asset → AssetItemResponse
# ---------------------------------------------------------------------------


def _to_response(asset: Asset) -> AssetItemResponse:
    """Serialize an Asset ORM instance to a Pydantic response model."""
    tags_data = asset.tags or {}
    return AssetItemResponse(
        id=asset.id,
        name=asset.name,
        type=asset.type,
        file_url=asset.file_url,
        preview_url=asset.preview_url,
        tags=AssetTags(
            theme=tags_data.get("theme") or ["Others"],
            mood=tags_data.get("mood") or [],
            color=tags_data.get("color") or [],
            layout=tags_data.get("layout"),
        ),
        is_system=asset.is_system,
        is_active=asset.is_active,
        created_by=asset.created_by,
        created_at=asset.created_at,
    )


# ---------------------------------------------------------------------------
# US1 — Browse & filter assets
# ---------------------------------------------------------------------------


@router.get("", summary="List & filter graphic assets")
async def list_assets(
    type: Optional[str] = None,
    theme: Optional[str] = None,
    mood: Optional[str] = None,
    color: Optional[str] = None,
    page: int = 1,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    """
    Return a paginated list of active assets optionally filtered by type and
    JSONB tag values.

    Query parameters:
    - **type**: sticker | frame | filter | background
    - **theme**: e.g. birthday, wedding
    - **mood**: e.g. happy, romantic
    - **color**: e.g. red, yellow
    - **page**: 1-based page number (default 1)
    - **limit**: items per page (default 50)
    """
    if page < 1:
        page = 1
    if limit < 1 or limit > 200:
        limit = 50

    query = select(Asset).where(Asset.is_active.is_(True))

    if type:
        query = query.where(Asset.type == type)

    # JSONB containment filters using GIN index
    if theme:
        query = query.where(Asset.tags["theme"].astext.contains(theme))
    if mood:
        query = query.where(Asset.tags["mood"].astext.contains(mood))
    if color:
        query = query.where(Asset.tags["color"].astext.contains(color))

    # Total count (before pagination)
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # Apply pagination
    offset = (page - 1) * limit
    query = query.order_by(Asset.created_at.desc()).offset(offset).limit(limit)
    result = await db.execute(query)
    assets = result.scalars().all()

    items = [_to_response(a) for a in assets]
    list_resp = AssetListResponse(items=items, total=total, page=page, limit=limit)

    return success_response(
        data=list_resp.model_dump(),
        message="Assets retrieved successfully",
    )


# ---------------------------------------------------------------------------
# US3 — AI recommendations (must precede /{id} to avoid route shadowing)
# ---------------------------------------------------------------------------


@router.get("/ai-recommendations", summary="AI Concept Advisor asset feed")
async def ai_recommendations(
    theme: Optional[str] = None,
    mood: Optional[str] = None,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    """
    Return assets suitable for AI Concept Advisor recommendations.

    **Guarantees**:
    - Excludes ALL assets whose ``theme`` tag contains ``"Others"``.
    - Applies optional contextual filters for theme and mood.

    This endpoint requires no authentication so the AI module can call it
    freely within the backend.
    """
    if limit < 1 or limit > 100:
        limit = 20

    # Base exclusion: never return "Others"-tagged assets
    query = select(Asset).where(
        Asset.is_active.is_(True),
        Asset.tags["theme"].astext.not_like('%"Others"%'),
    )

    if theme:
        query = query.where(Asset.tags["theme"].astext.contains(theme))
    if mood:
        query = query.where(Asset.tags["mood"].astext.contains(mood))

    query = query.order_by(Asset.created_at.desc()).limit(limit)
    result = await db.execute(query)
    assets = result.scalars().all()

    # Double-check: filter out any "Others" (case-insensitive) or empty theme
    filtered = [
        a
        for a in assets
        if (a.tags or {}).get("theme")
        and not any(
            isinstance(t, str) and t.strip().lower() == "others"
            for t in (a.tags or {}).get("theme", [])
        )
    ]
    items = [_to_response(a) for a in filtered]

    list_resp = AssetListResponse(items=items, total=len(items), page=1, limit=limit)

    return success_response(
        data=list_resp.model_dump(),
        message="AI recommendation assets retrieved successfully",
    )


# ---------------------------------------------------------------------------
# US2 — Upload asset
# ---------------------------------------------------------------------------


@router.post("/upload", summary="Upload a new graphic asset", status_code=201)
async def upload_asset(
    file: UploadFile = File(..., description="Image file: PNG, SVG, WebP (max 5 MB)"),
    name: str = Form(..., min_length=1, max_length=100),
    type: str = Form(...),
    tags: Optional[str] = Form(None, description="JSON string of AssetTags"),
    is_system: bool = Form(False),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_host),
):
    """
    Upload a sticker, frame, or other graphic asset to Cloudinary and register
    it in the database.

    - Only Host or Admin accounts may call this endpoint.
    - ``is_system=True`` is restricted to Admin only.
    - Files without explicit tags receive ``theme: ["Others"]`` automatically.
    """
    # Validate asset type
    allowed_types = {"sticker", "frame", "filter", "background"}
    if type not in allowed_types:
        return error_response(
            message=f"Invalid asset type. Must be one of: {', '.join(sorted(allowed_types))}",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    # Admin-only: is_system guard
    if is_system and current_user.role != "admin":
        return error_response(
            message="Only administrators can create system assets.",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    # Validate MIME type
    if file.content_type not in ALLOWED_MIME_TYPES:
        return error_response(
            message=f"Unsupported file type '{file.content_type}'. Allowed: PNG, SVG, WebP, JPEG.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    # Read and validate file size
    file_bytes = await file.read()
    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        return error_response(
            message="File size exceeds the 5 MB limit.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    # Parse tags with "Others" fallback
    asset_tags: AssetTags
    if tags:
        try:
            tags_dict = json.loads(tags)
            asset_tags = AssetTags(**tags_dict)
        except (json.JSONDecodeError, ValueError):
            asset_tags = AssetTags()  # defaults to theme: ["Others"]
    else:
        asset_tags = AssetTags()

    # Upload to Cloudinary
    public_id = f"asset-{uuid.uuid4().hex[:12]}"
    try:
        upload_result = await cloudinary_service.upload_asset_image(
            file_bytes=file_bytes,
            public_id=public_id,
            folder="snapbooth/assets",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Cloudinary upload failed: {exc}",
        ) from exc

    file_url: str = upload_result["secure_url"]
    full_public_id: str = upload_result["public_id"]
    preview_url: str = cloudinary_service.build_preview_url(file_url)

    # Persist to database
    asset = Asset(
        name=name,
        type=type,
        file_url=file_url,
        preview_url=preview_url,
        tags=asset_tags.model_dump(),
        is_system=is_system,
        is_active=True,
        created_by=current_user.id,
        public_id=full_public_id,
    )
    db.add(asset)
    await db.flush()
    await db.refresh(asset)

    return success_response(
        data=_to_response(asset).model_dump(),
        message="Asset uploaded successfully.",
        status_code=status.HTTP_201_CREATED,
    )


# ---------------------------------------------------------------------------
# US4 — Asset detail & soft delete
# ---------------------------------------------------------------------------


@router.get("/{asset_id}", summary="Get asset detail")
async def get_asset(
    asset_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return a single active asset by ID."""
    result = await db.execute(
        select(Asset).where(Asset.id == asset_id, Asset.is_active.is_(True))
    )
    asset = result.scalar_one_or_none()

    if not asset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Asset not found or has been deactivated.",
        )

    return success_response(
        data=_to_response(asset).model_dump(),
        message="Asset retrieved successfully.",
    )


@router.delete("/{asset_id}", summary="Soft-delete an asset")
async def soft_delete_asset(
    asset_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Deactivate an asset (soft delete).

    - Admin can deactivate any asset.
    - Host can only deactivate their own assets.
    - The asset image on Cloudinary is **never** deleted to protect existing
      album photos that may reference it.
    """
    result = await db.execute(
        select(Asset).where(Asset.id == asset_id, Asset.is_active.is_(True))
    )
    asset = result.scalar_one_or_none()

    if not asset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Asset not found or already deactivated.",
        )

    # Ownership check
    is_owner = asset.created_by == current_user.id
    is_admin = current_user.role == "admin"

    if not (is_owner or is_admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this asset.",
        )

    asset.is_active = False
    await db.flush()

    return success_response(
        data={"id": str(asset.id), "is_active": False},
        message="Asset deactivated successfully.",
    )
