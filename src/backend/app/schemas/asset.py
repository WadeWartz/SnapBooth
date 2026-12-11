"""
Pydantic schemas for the Sticker & Asset Management API.

Follows the contracts defined in:
  specs/003-sticker-asset-management/contracts/asset-schemas.json
"""

import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Tags model
# ---------------------------------------------------------------------------


class AssetTags(BaseModel):
    """
    Structured metadata tags for an asset.

    If no tags are supplied by the caller the ``theme`` list automatically
    falls back to ``["Others"]`` so the asset is correctly excluded from AI
    recommendation results.
    """

    theme: List[str] = Field(default_factory=lambda: ["Others"])
    mood: List[str] = Field(default_factory=list)
    color: List[str] = Field(default_factory=list)
    layout: Optional[str] = Field(default=None, description="Frame layout compatibility: 1x1 | 2x2 | 1x4")

    @field_validator("theme", mode="before")
    @classmethod
    def ensure_others_fallback(cls, v: List[str]) -> List[str]:
        """Replace empty theme list with the 'Others' sentinel."""
        if not v:
            return ["Others"]
        return v

    @field_validator("layout", mode="before")
    @classmethod
    def normalize_layout(cls, v: Optional[str]) -> Optional[str]:
        if v is None or (isinstance(v, str) and not v.strip()):
            return None
        normalized = str(v).strip().lower()
        if normalized in {"single", "polaroid"}:
            return "1x1"
        if normalized in {"1x1", "2x2", "1x4"}:
            return normalized
        return None


# ---------------------------------------------------------------------------
# Request / form helpers
# ---------------------------------------------------------------------------


class AssetUploadForm(BaseModel):
    """
    Mirrors the multipart/form-data fields accepted by POST /assets/upload.
    Used for documentation and validation logic; actual binding uses FastAPI
    Form() directly in the endpoint.
    """

    name: str = Field(..., min_length=1, max_length=100, description="Human-readable asset name")
    type: str = Field(..., description="Asset category: sticker | frame | filter | background")
    tags: Optional[str] = Field(None, description="JSON string of AssetTags; omit for 'Others' fallback")
    is_system: bool = Field(False, description="Mark as a shared system asset (Admin only)")

    @field_validator("type")
    @classmethod
    def validate_asset_type(cls, v: str) -> str:
        allowed = {"sticker", "frame", "filter", "background"}
        if v not in allowed:
            raise ValueError(f"type must be one of {sorted(allowed)}")
        return v


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------


class AssetItemResponse(BaseModel):
    """Single asset representation returned by list and detail endpoints."""

    id: uuid.UUID
    name: str
    type: str
    file_url: str
    preview_url: Optional[str] = None
    tags: AssetTags
    is_system: bool
    is_active: bool
    created_by: Optional[uuid.UUID] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AssetListResponse(BaseModel):
    """Paginated list of assets."""

    items: List[AssetItemResponse]
    total: int
    page: int
    limit: int
