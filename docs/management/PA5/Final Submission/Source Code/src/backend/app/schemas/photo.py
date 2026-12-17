"""
Pydantic schemas for Photo data transfer objects (DTOs).
"""

import uuid
from datetime import datetime
from typing import Literal, Optional, List
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class CanvasMetadata(BaseModel):
    """Persisted editor selections associated with the exported photo."""

    frame_id: Optional[uuid.UUID] = None
    filter: Literal["original", "warm", "monochrome"] = "original"


class PhotoCreateRequest(BaseModel):
    """Payload to capture and save a new photo to an event."""

    event_id: Optional[uuid.UUID] = None
    event_code: Optional[str] = Field(default=None, max_length=10)
    uploader_name: str = Field(..., min_length=1, max_length=60, description="Display name of the photographer")
    image_data: str = Field(
        ...,
        min_length=30,
        max_length=7_000_000,
        description="Base64 image data URL exported by the photo editor (5 MiB decoded limit)",
    )
    thumbnail_data: Optional[str] = Field(default=None, description="Optional thumbnail image data")
    layout_type: str = Field(default="single", pattern="^(1x4|2x2|polaroid|single)$")
    guest_session_id: Optional[uuid.UUID] = None
    canvas_metadata: Optional[CanvasMetadata] = None

    @model_validator(mode="after")
    def require_event_identifier(self) -> "PhotoCreateRequest":
        if not self.event_id and not (self.event_code and self.event_code.strip()):
            raise ValueError("event_id or event_code is required.")
        if self.event_code is not None:
            self.event_code = self.event_code.strip().upper()
        return self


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
    canvas_metadata: Optional[dict] = None

    model_config = ConfigDict(from_attributes=True)


class PhotoListResponse(BaseModel):
    """List response of photo items."""

    photos: List[PhotoRead]
    total: int


class PhotoReportCreateRequest(BaseModel):
    """Payload submitted by a Guest to report an event photo."""

    reason: str = Field(..., min_length=3, max_length=500)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        trimmed = value.strip()
        if len(trimmed) < 3:
            raise ValueError("reason must be at least 3 non-whitespace characters")
        return trimmed


class PhotoModerationStatusUpdateRequest(BaseModel):
    """Payload submitted by an Event Host to update a photo's moderation status."""

    status: Literal["pending", "approved", "rejected", "hidden"]
