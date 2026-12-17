"""
Pydantic v2 request and response schemas for Photobooth Session & Event Management (SB-63).
"""

import uuid
from datetime import datetime, timezone
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.auth import GuestPrincipal

AllowedLayout = Literal["1x4", "2x2", "polaroid", "single"]
EventStatus = Literal["draft", "active", "locked", "archived"]
CountdownSec = Literal[3, 5, 10]


def _normalize_utc(dt: Optional[datetime]) -> Optional[datetime]:
    """Ensure datetime is timezone-aware in UTC for safe comparisons."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _deduplicate_layouts(layouts: List[AllowedLayout]) -> List[AllowedLayout]:
    """Deduplicate allowed_layouts while preserving order and requiring at least one layout."""
    if not layouts:
        raise ValueError("allowed_layouts must contain at least one layout.")
    seen = set()
    deduped: List[AllowedLayout] = []
    for item in layouts:
        if item not in seen:
            seen.add(item)
            deduped.append(item)
    return deduped


class EventCreateRequest(BaseModel):
    """Payload for creating a new photobooth event session."""

    title: str = Field(..., min_length=1, max_length=150)
    description: Optional[str] = Field(default=None, max_length=2000)
    status: EventStatus = Field(default="draft")
    is_moderated: bool = Field(default=False)
    countdown_sec: CountdownSec = Field(default=5)
    allowed_layouts: List[AllowedLayout] = Field(
        default_factory=lambda: ["1x4", "2x2"],
        min_length=1,
    )
    start_time: Optional[datetime] = Field(default=None)
    end_time: Optional[datetime] = Field(default=None)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Event title must not be blank.")
        if len(trimmed) > 150:
            raise ValueError("Event title must not exceed 150 characters.")
        return trimmed

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        trimmed = value.strip()
        return trimmed if trimmed else None

    @field_validator("allowed_layouts")
    @classmethod
    def validate_allowed_layouts(cls, value: List[AllowedLayout]) -> List[AllowedLayout]:
        return _deduplicate_layouts(value)

    @model_validator(mode="after")
    def validate_schedule_window(self) -> "EventCreateRequest":
        start = _normalize_utc(self.start_time)
        end = _normalize_utc(self.end_time)
        if start is not None and end is not None and end <= start:
            raise ValueError("end_time must be strictly later than start_time.")
        self.start_time = start
        self.end_time = end
        return self


class EventUpdateRequest(BaseModel):
    """Payload for updating mutable event configuration fields."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=150)
    description: Optional[str] = Field(default=None, max_length=2000)
    status: Optional[EventStatus] = Field(default=None)
    is_moderated: Optional[bool] = Field(default=None)
    countdown_sec: Optional[CountdownSec] = Field(default=None)
    allowed_layouts: Optional[List[AllowedLayout]] = Field(default=None, min_length=1)
    start_time: Optional[datetime] = Field(default=None)
    end_time: Optional[datetime] = Field(default=None)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Event title must not be blank.")
        if len(trimmed) > 150:
            raise ValueError("Event title must not exceed 150 characters.")
        return trimmed

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        trimmed = value.strip()
        return trimmed if trimmed else None

    @field_validator("allowed_layouts")
    @classmethod
    def validate_allowed_layouts(
        cls, value: Optional[List[AllowedLayout]]
    ) -> Optional[List[AllowedLayout]]:
        if value is None:
            return None
        return _deduplicate_layouts(value)

    @model_validator(mode="after")
    def validate_schedule_window(self) -> "EventUpdateRequest":
        start = _normalize_utc(self.start_time) if "start_time" in self.model_fields_set else None
        end = _normalize_utc(self.end_time) if "end_time" in self.model_fields_set else None
        if start is not None and end is not None and end <= start:
            raise ValueError("end_time must be strictly later than start_time.")
        if "start_time" in self.model_fields_set:
            self.start_time = start
        if "end_time" in self.model_fields_set:
            self.end_time = end
        return self


class EventStatusUpdateRequest(BaseModel):
    """Payload for transitioning an event's lifecycle status."""

    status: EventStatus


class EventRead(BaseModel):
    """Full event representation returned to the owning Host or Admin."""

    id: uuid.UUID
    host_id: uuid.UUID
    title: str
    description: Optional[str] = None
    event_code: str
    qr_code_url: str
    status: EventStatus
    is_moderated: bool
    countdown_sec: int
    allowed_layouts: List[str]
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    guest_count: int = 0
    photo_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class EventListResponse(BaseModel):
    """Paginated list of Host events."""

    items: List[EventRead]
    total: int
    page: int
    size: int


class EventPublicRead(BaseModel):
    """Public event studio configuration returned to Guests looking up or joining by code."""

    id: uuid.UUID
    title: str
    description: Optional[str] = None
    event_code: str
    status: EventStatus
    is_moderated: bool
    countdown_sec: int
    allowed_layouts: List[str]
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    is_accepting_guests: bool

    model_config = ConfigDict(from_attributes=True)


class GuestJoinRequest(BaseModel):
    """Payload for a Guest joining an active event session via event_code."""

    display_name: Optional[str] = Field(default=None, max_length=60)
    device_fingerprint: Optional[str] = Field(default=None, max_length=255)

    @field_validator("display_name")
    @classmethod
    def normalize_display_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        trimmed = value.strip()
        return trimmed if trimmed else None

    @field_validator("device_fingerprint")
    @classmethod
    def normalize_fingerprint(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        trimmed = value.strip()
        return trimmed if trimmed else None


class GuestJoinResponse(BaseModel):
    """Response returned when a Guest joins an active event session."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    session_id: uuid.UUID
    guest: GuestPrincipal
    event: EventPublicRead
