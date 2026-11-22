"""
Pydantic schemas for Photo data transfer objects (DTOs).
"""

import uuid
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict, Field


class PhotoCreateRequest(BaseModel):
    """Payload to capture and save a new photo to an event."""

    event_id: Optional[uuid.UUID] = None
    event_code: Optional[str] = Field(default=None, max_length=10)
    uploader_name: str = Field(..., min_length=1, max_length=60, description="Display name of the photographer")
    image_data: str = Field(..., min_length=10, description="Data URL or image URL of the captured photo")
    thumbnail_data: Optional[str] = Field(default=None, description="Optional thumbnail image data")
    layout_type: str = Field(default="single", pattern="^(1x4|2x2|polaroid|single)$")
    guest_session_id: Optional[uuid.UUID] = None


class PhotoRead(BaseModel):
    """Representation of a persisted photo record."""

    id: uuid.UUID
    event_id: uuid.UUID
    guest_session_id: Optional[uuid.UUID] = None
    public_id: str
    uploader_name: str
    image_url: str
    thumbnail_url: str
    layout_type: str
    status: str
    is_favorite: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PhotoListResponse(BaseModel):
    """List response of photo items."""

    photos: List[PhotoRead]
    total: int
