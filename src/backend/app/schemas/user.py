import re
import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

PASSWORD_SPECIAL_REGEX = re.compile(r"[!@#$%^&*(),.?\":{}|<>\-_=+\[\]\\;'/`~]")
CLOUDINARY_URL_REGEX = re.compile(r"^https://res\.cloudinary\.com/.+")


def validate_password_complexity(password: str) -> str:
    """Enforce password complexity: 8-128 chars, >=1 digit, >=1 special symbol."""
    if len(password) < 8 or len(password) > 128:
        raise ValueError("Password must be between 8 and 128 characters long.")
    if not re.search(r"\d", password):
        raise ValueError("Password must contain at least one numeric digit (0-9).")
    if not PASSWORD_SPECIAL_REGEX.search(password):
        raise ValueError("Password must contain at least one special character.")
    return password


class UserRead(BaseModel):
    """Public profile representation of a Host or Admin user (never exposes password hash)."""

    id: uuid.UUID
    email: EmailStr
    full_name: str
    avatar_url: Optional[str] = None
    contact_info: Optional[str] = None
    role: str
    oauth_provider: str = "local"
    is_active: bool
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class UserUpdate(BaseModel):
    """Payload for updating authenticated Host/Admin profile attributes."""

    full_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    avatar_url: Optional[str] = Field(default=None, max_length=512)
    contact_info: Optional[str] = Field(default=None, max_length=255)

    @field_validator("full_name")
    @classmethod
    def strip_full_name(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            stripped = v.strip()
            if not stripped:
                raise ValueError("Full name cannot be blank.")
            return stripped
        return v

    @field_validator("avatar_url")
    @classmethod
    def validate_cloudinary_url(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if not CLOUDINARY_URL_REGEX.match(v):
                raise ValueError(
                    "avatar_url must be a valid HTTPS Cloudinary URL (https://res.cloudinary.com/...)."
                )
        return v


class ChangePasswordRequest(BaseModel):
    """Payload for changing password when already authenticated."""

    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def check_new_password_strength(cls, v: str) -> str:
        return validate_password_complexity(v)

    @model_validator(mode="after")
    def verify_passwords_match(self) -> "ChangePasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("new_password and confirm_password do not match.")
        return self
