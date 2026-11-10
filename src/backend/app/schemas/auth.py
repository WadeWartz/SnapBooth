from typing import Literal, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.schemas.user import UserRead, validate_password_complexity


class RegisterRequest(BaseModel):
    """Host account registration payload."""

    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=1, max_length=120)
    contact_info: Optional[str] = Field(default=None, max_length=255)
    terms_accepted: bool = Field(...)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        if isinstance(v, str):
            return v.strip().lower()
        return v

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Full name cannot be blank.")
        return stripped

    @field_validator("password")
    @classmethod
    def check_password_complexity(cls, v: str) -> str:
        return validate_password_complexity(v)


class LoginRequest(BaseModel):
    """Host and Admin credential login payload."""

    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1)
    remember_me: bool = False

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        if isinstance(v, str):
            cleaned = v.strip().lower()
            if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
                raise ValueError("Invalid email format.")
            return cleaned
        return v


class RefreshTokenRequest(BaseModel):
    """Payload to exchange a refresh token for a fresh access token."""

    refresh_token: str = Field(..., min_length=1)


class TokenPairResponse(BaseModel):
    """Authenticated session response containing access and refresh tokens plus user profile."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserRead


class AccessTokenResponse(BaseModel):
    """Response returned upon refreshing an access token."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int


class GoogleAuthRequest(BaseModel):
    """Payload for Google OAuth 2.0 1-click sign-in."""

    id_token: str = Field(..., min_length=1)
    remember_me: bool = False


class ForgotPasswordRequest(BaseModel):
    """Payload to initiate password recovery."""

    email: str = Field(..., min_length=3, max_length=255)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        if isinstance(v, str):
            cleaned = v.strip().lower()
            if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
                raise ValueError("Invalid email format.")
            return cleaned
        return v


class ResetPasswordRequest(BaseModel):
    """Payload to complete password recovery using a single-use reset token."""

    token: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def check_password_strength(cls, v: str) -> str:
        return validate_password_complexity(v)

    @model_validator(mode="after")
    def check_passwords_match(self) -> "ResetPasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("new_password and confirm_password do not match.")
        return self


class GuestSessionRequest(BaseModel):
    """Payload to initialize an ephemeral guest session for a target event."""

    event_id: str = Field(..., min_length=1, max_length=100)
    nickname: Optional[str] = Field(default=None, max_length=50)

    @field_validator("event_id")
    @classmethod
    def strip_event_id(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("event_id cannot be blank.")
        return stripped


class GuestNicknameUpdateRequest(BaseModel):
    """Payload for a guest to update their display nickname during an active session."""

    nickname: str = Field(..., min_length=1, max_length=50)

    @field_validator("nickname")
    @classmethod
    def strip_nickname(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Nickname cannot be blank.")
        return stripped


class GuestPrincipal(BaseModel):
    """Decoded ephemeral Guest session claims."""

    guest_id: str
    event_id: str
    nickname: str
    role: Literal["guest"] = "guest"


class GuestTokenResponse(BaseModel):
    """Response returned when initializing or updating an ephemeral guest session."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    guest: GuestPrincipal
