import random
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import httpx
from fastapi import HTTPException, status
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    create_jwt_token,
    decode_jwt_token,
    generate_reset_token,
    hash_password,
    hash_reset_token,
    verify_password,
)
from app.models.password_reset import PasswordResetToken
from app.models.user import User
from app.schemas.auth import (
    AccessTokenResponse,
    ForgotPasswordRequest,
    GoogleAuthRequest,
    GuestNicknameUpdateRequest,
    GuestPrincipal,
    GuestSessionRequest,
    GuestTokenResponse,
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenPairResponse,
)
from app.schemas.user import UserRead

CREATIVE_PREFIXES = ["Guest", "HappySnapper", "PartyStar", "FlashFriend", "SmileMaker"]


def generate_fallback_nickname() -> str:
    """Generate a friendly creative fallback nickname for anonymous event guests."""
    prefix = random.choice(CREATIVE_PREFIXES)
    number = random.randint(100, 999)
    return f"{prefix}_{number}"


def _build_token_pair(user: User, remember_me: bool = False) -> TokenPairResponse:
    access_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    refresh_days = (
        settings.REMEMBER_ME_EXPIRE_DAYS
        if remember_me
        else settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    refresh_expires = timedelta(days=refresh_days)

    access_token = create_jwt_token(
        subject=str(user.id),
        role=user.role,
        token_type="access",
        expires_delta=access_expires,
    )
    refresh_token = create_jwt_token(
        subject=str(user.id),
        role=user.role,
        token_type="refresh",
        expires_delta=refresh_expires,
        extra_claims={"remember_me": remember_me},
    )

    return TokenPairResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=int(access_expires.total_seconds()),
        user=UserRead.model_validate(user),
    )


async def register_host(
    db: AsyncSession,
    payload: RegisterRequest,
) -> TokenPairResponse:
    """Register a new Host account with password hashing and terms verification."""
    if not payload.terms_accepted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You must accept the Terms of Service and Privacy Policy to register.",
        )

    normalized_email = payload.email.strip().lower()
    existing = await db.execute(select(User).where(User.email == normalized_email))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email address is already registered.",
        )

    new_user = User(
        email=normalized_email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        contact_info=payload.contact_info.strip() if payload.contact_info else None,
        role="host",
        oauth_provider="local",
        terms_accepted_at=datetime.now(timezone.utc),
        is_active=True,
    )
    db.add(new_user)
    await db.flush()
    await db.refresh(new_user)

    return _build_token_pair(new_user, remember_me=False)


async def authenticate_user(
    db: AsyncSession,
    payload: LoginRequest,
) -> TokenPairResponse:
    """Authenticate a Host or Admin via email and password."""
    normalized_email = payload.email.strip().lower()
    result = await db.execute(select(User).where(User.email == normalized_email))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.hashed_password and user.oauth_provider == "google":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This account uses Google Sign-In. Please sign in with Google or reset your password.",
        )

    if not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated or suspended.",
        )

    return _build_token_pair(user, remember_me=payload.remember_me)


async def refresh_access_token(
    db: AsyncSession,
    payload: RefreshTokenRequest,
) -> AccessTokenResponse:
    """Validate an active refresh token and issue a fresh short-lived access token."""
    try:
        decoded = decode_jwt_token(payload.refresh_token)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        )

    if decoded.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Provided token is not a valid refresh token.",
        )

    sub = decoded.get("sub")
    try:
        user_id = uuid.UUID(str(sub))
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed refresh token subject.",
        )

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated or suspended.",
        )

    access_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    new_access_token = create_jwt_token(
        subject=str(user.id),
        role=user.role,
        token_type="access",
        expires_delta=access_expires,
    )

    return AccessTokenResponse(
        access_token=new_access_token,
        token_type="bearer",
        expires_in=int(access_expires.total_seconds()),
    )


async def verify_google_id_token(id_token: str) -> Dict[str, Any]:
    """Verify Google OAuth ID token asynchronously via Google's tokeninfo endpoint."""
    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.get(
            "https://oauth2.googleapis.com/tokeninfo",
            params={"id_token": id_token},
        )
    if response.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google OAuth token.",
        )
    token_data = response.json()
    if str(token_data.get("email_verified")).lower() != "true":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google account email is not verified.",
        )
    return token_data


async def authenticate_google_oauth(
    db: AsyncSession,
    payload: GoogleAuthRequest,
) -> TokenPairResponse:
    """Authenticate or auto-provision a Host account via Google OAuth 2.0."""
    token_info = await verify_google_id_token(payload.id_token)
    email = str(token_info.get("email", "")).strip().lower()
    google_sub = str(token_info.get("sub", "")).strip()
    full_name = str(token_info.get("name") or email.split("@")[0]).strip()[:120]

    if not email or not google_sub:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google token is missing required identity claims.",
        )

    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if user is None:
        user = User(
            email=email,
            hashed_password=None,
            full_name=full_name,
            role="host",
            oauth_provider="google",
            oauth_sub=google_sub,
            terms_accepted_at=datetime.now(timezone.utc),
            is_active=True,
        )
        db.add(user)
        await db.flush()
        await db.refresh(user)
    else:
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is deactivated or suspended.",
            )
        if not user.oauth_sub:
            user.oauth_sub = google_sub
            await db.flush()
            await db.refresh(user)

    return _build_token_pair(user, remember_me=payload.remember_me)


async def initiate_password_reset(
    db: AsyncSession,
    payload: ForgotPasswordRequest,
) -> Optional[str]:
    """Generate a 15-minute single-use password reset token if the email exists."""
    normalized_email = payload.email.strip().lower()
    result = await db.execute(select(User).where(User.email == normalized_email))
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        return None

    raw_token = generate_reset_token()
    token_digest = hash_reset_token(raw_token)
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES)

    reset_entry = PasswordResetToken(
        user_id=user.id,
        token_hash=token_digest,
        expires_at=expires_at,
        used_at=None,
    )
    db.add(reset_entry)
    await db.flush()

    return raw_token


async def complete_password_reset(
    db: AsyncSession,
    payload: ResetPasswordRequest,
) -> None:
    """Validate and consume a single-use password reset token and update password."""
    token_digest = hash_reset_token(payload.token.strip())
    result = await db.execute(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == token_digest)
    )
    reset_record = result.scalar_one_or_none()

    if not reset_record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token.",
        )

    if reset_record.used_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset token has already been used.",
        )

    now = datetime.now(timezone.utc)
    expires_at = reset_record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password reset token has expired.",
        )

    user_result = await db.execute(select(User).where(User.id == reset_record.user_id))
    user = user_result.scalar_one_or_none()

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User account is unavailable.",
        )

    user.hashed_password = hash_password(payload.new_password)
    user.updated_at = now
    reset_record.used_at = now
    await db.flush()


def create_guest_session(payload: GuestSessionRequest) -> GuestTokenResponse:
    """Issue a stateless, event-scoped Guest JWT with custom or fallback nickname."""
    guest_id = str(uuid.uuid4())
    raw_nick = payload.nickname.strip() if payload.nickname else ""
    nickname = raw_nick if raw_nick else generate_fallback_nickname()

    expires_delta = timedelta(hours=settings.GUEST_TOKEN_EXPIRE_HOURS)
    token = create_jwt_token(
        subject=guest_id,
        role="guest",
        token_type="guest",
        expires_delta=expires_delta,
        extra_claims={
            "event_id": payload.event_id,
            "nickname": nickname,
        },
    )

    principal = GuestPrincipal(
        guest_id=guest_id,
        event_id=payload.event_id,
        nickname=nickname,
        role="guest",
    )
    return GuestTokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=int(expires_delta.total_seconds()),
        guest=principal,
    )


def update_guest_nickname(
    current_guest: GuestPrincipal,
    payload: GuestNicknameUpdateRequest,
) -> GuestTokenResponse:
    """Issue an updated Guest JWT preserving guest_id and event_id with the new nickname."""
    expires_delta = timedelta(hours=settings.GUEST_TOKEN_EXPIRE_HOURS)
    new_nickname = payload.nickname.strip()

    token = create_jwt_token(
        subject=current_guest.guest_id,
        role="guest",
        token_type="guest",
        expires_delta=expires_delta,
        extra_claims={
            "event_id": current_guest.event_id,
            "nickname": new_nickname,
        },
    )

    updated_principal = GuestPrincipal(
        guest_id=current_guest.guest_id,
        event_id=current_guest.event_id,
        nickname=new_nickname,
        role="guest",
    )
    return GuestTokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=int(expires_delta.total_seconds()),
        guest=updated_principal,
    )
