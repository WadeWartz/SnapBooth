"""Public layout metadata and frame catalogue for the guest photo studio."""

from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.responses import success_response
from app.db.session import get_db
from app.models.asset import Asset

router = APIRouter(tags=["Photo Studio"])

LAYOUTS = [
    {
        "id": "single",
        "name": "Single photo",
        "description": "One landscape photo",
        "capture_count": 1,
        "width": 1200,
        "height": 900,
        "columns": 1,
        "rows": 1,
    },
    {
        "id": "2x2",
        "name": "2 x 2 grid",
        "description": "Four photos in a square grid",
        "capture_count": 4,
        "width": 1200,
        "height": 1200,
        "columns": 2,
        "rows": 2,
    },
    {
        "id": "1x4",
        "name": "Four-photo strip",
        "description": "Four photos in a vertical strip",
        "capture_count": 4,
        "width": 600,
        "height": 1800,
        "columns": 1,
        "rows": 4,
    },
    {
        "id": "polaroid",
        "name": "Polaroid",
        "description": "One photo with a white instant-film border",
        "capture_count": 1,
        "width": 900,
        "height": 1050,
        "columns": 1,
        "rows": 1,
    },
]


@router.get("/frames", summary="List active photo frames")
async def list_frames(
    theme: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """Return active frame assets, including original and preview image URLs."""
    result = await db.execute(
        select(Asset)
        .where(Asset.type == "frame", Asset.is_active.is_(True))
        .order_by(Asset.created_at.desc())
    )
    assets = result.scalars().all()
    if theme:
        normalized_theme = theme.strip().casefold()
        assets = [
            asset
            for asset in assets
            if any(
                str(tag).casefold() == normalized_theme
                for tag in (asset.tags or {}).get("theme", [])
            )
        ]

    items = [
        {
            "id": str(asset.id),
            "name": asset.name,
            "file_url": asset.file_url,
            "preview_url": asset.preview_url or asset.file_url,
            "tags": asset.tags or {},
            "themes": (asset.tags or {}).get("theme", []),
            "layout": (asset.tags or {}).get("layout"),
        }
        for asset in assets
    ]
    return success_response(
        data={"items": items, "total": len(items)},
        message="Photo frames retrieved successfully",
    )


@router.get("/layouts", summary="List supported photo layouts")
async def list_layouts():
    """Return the layout identifiers, capture counts, and composition dimensions."""
    return success_response(
        data={"items": LAYOUTS, "total": len(LAYOUTS)},
        message="Photo layouts retrieved successfully",
    )
