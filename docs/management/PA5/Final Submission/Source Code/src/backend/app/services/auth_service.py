import random
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import httpx
from fastapi import HTTPException, status
from jose import JWTError
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    create_jwt_token,
    decode_jwt_token,
    generate_reset_token,
    get_session_revision,
    hash_password,
    hash_reset_token,
    verify_password,
)
from app.models.event import Event
from app.models.guest_session import GuestSession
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
from app.services import email_service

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
    session_rev = get_session_revision(user.hashed_password)

    access_token = create_jwt_token(
        subject=str(user.id),
        role=user.role,
        token_type="access",
        expires_delta=access_expires,
        extra_claims={
            "rev": session_rev,
            "session_revision": user.session_revision,
        },
    )
    refresh_token = create_jwt_token(
        subject=str(user.id),
        role=user.role,
        token_type="refresh",
        expires_delta=refresh_expires,
        extra_claims={
            "remember_me": remember_me,
            "rev": session_rev,
            "session_revision": user.session_revision,
        },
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

    if not user or user.is_deleted:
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

    if not user or user.is_deleted:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated or suspended.",
        )

    session_rev = get_session_revision(user.hashed_password)
    token_rev = decoded.get("rev")
    if token_rev is not None and token_rev != session_rev:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been invalidated due to a credential update.",
        )
    if decoded.get("session_revision", 0) != user.session_revision:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been invalidated.",
        )

    access_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    new_access_token = create_jwt_token(
        subject=str(user.id),
        role=user.role,
        token_type="access",
        expires_delta=access_expires,
        extra_claims={
            "rev": session_rev,
            "session_revision": user.session_revision,
        },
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

    aud = token_data.get("aud")
    if aud != settings.GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google token audience does not match configured client ID.",
        )

    iss = token_data.get("iss")
    if iss and iss not in ("accounts.google.com", "https://accounts.google.com"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google token issuer.",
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
        if not user.is_active or user.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is deactivated or suspended.",
            )
        if user.oauth_sub and user.oauth_sub != google_sub:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Google account subject does not match the linked account.",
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

    if not user or not user.is_active or user.is_deleted:
        return None

    now = datetime.now(timezone.utc)
    # Invalidate any previously issued unused reset tokens for this user
    await db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        )
        .values(used_at=now)
    )

    raw_token = generate_reset_token()
    token_digest = hash_reset_token(raw_token)
    expires_at = now + timedelta(minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES)

    reset_entry = PasswordResetToken(
        user_id=user.id,
        token_hash=token_digest,
        expires_at=expires_at,
        used_at=None,
    )
    db.add(reset_entry)
    await db.flush()

    await email_service.send_password_reset_email(
        to_email=user.email,
        full_name=user.full_name,
        raw_token=raw_token,
    )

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

    if not user or not user.is_active or user.is_deleted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User account is unavailable.",
        )

    user.hashed_password = hash_password(payload.new_password)
    user.updated_at = now
    reset_record.used_at = now

    # Mark any other unused reset tokens for this user as consumed
    await db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        )
        .values(used_at=now)
    )
    await db.flush()


async def _find_event_for_guest(db: AsyncSession, event_identifier: str) -> Optional[Event]:
    """Lookup an Event by UUID or event_code if it exists in the database."""
    cleaned = event_identifier.strip()
    try:
        event_uuid = uuid.UUID(cleaned)
        res = await db.execute(select(Event).where(Event.id == event_uuid))
        event = res.scalar_one_or_none()
        if event is not None:
            return event
    except (ValueError, TypeError):
        pass

    res = await db.execute(select(Event).where(Event.event_code == cleaned.upper()))
    return res.scalar_one_or_none()


async def create_guest_session(
    payload: GuestSessionRequest,
    db: Optional[AsyncSession] = None,
) -> GuestTokenResponse:
    """Issue an event-scoped Guest JWT with custom or fallback nickname and persist GuestSession when Event exists."""
    guest_uuid = uuid.uuid4()
    guest_id = str(guest_uuid)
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

    if db is not None:
        event = await _find_event_for_guest(db, payload.event_id)
        if event is not None:
            now = datetime.now(timezone.utc)
            start_time = (
                event.start_time.replace(tzinfo=timezone.utc)
                if event.start_time and event.start_time.tzinfo is None
                else event.start_time
            )
            end_time = (
                event.end_time.replace(tzinfo=timezone.utc)
                if event.end_time and event.end_time.tzinfo is None
                else event.end_time
            )
            if (
                event.is_deleted
                or event.status != "active"
                or (start_time is not None and now < start_time)
                or (end_time is not None and now > end_time)
            ):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Target event is not accepting new guest sessions.",
                )
            guest_record = GuestSession(
                id=guest_uuid,
                event_id=event.id,
                display_name=nickname,
                token_hash=hash_reset_token(token),
            )
            db.add(guest_record)
            await db.flush()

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


async def update_guest_nickname(
    current_guest: GuestPrincipal,
    payload: GuestNicknameUpdateRequest,
    db: Optional[AsyncSession] = None,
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

    if db is not None:
        try:
            guest_uuid = uuid.UUID(current_guest.guest_id)
            res = await db.execute(select(GuestSession).where(GuestSession.id == guest_uuid))
            guest_record = res.scalar_one_or_none()
            if guest_record is not None:
                guest_record.display_name = new_nickname
                guest_record.token_hash = hash_reset_token(token)
                guest_record.last_active_at = datetime.now(timezone.utc)
                await db.flush()
        except (ValueError, TypeError):
            pass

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
