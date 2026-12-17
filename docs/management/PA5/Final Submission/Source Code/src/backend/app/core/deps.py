import uuid
from dataclasses import dataclass
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_jwt_token, get_session_revision
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import GuestPrincipal

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class PhotoAlbumActor:
    guest: Optional[GuestPrincipal] = None
    user: Optional[User] = None


def _extract_bearer_token(
    credentials: Optional[HTTPAuthorizationCredentials],
) -> str:
    if not credentials or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
        )
    return credentials.credentials


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Validate Bearer access token and return the active persistent User (Host or Admin)."""
    token = _extract_bearer_token(credentials)
    try:
        payload = decode_jwt_token(token)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        )

    token_type = payload.get("type")
    role = payload.get("role")
    sub = payload.get("sub")

    if token_type == "guest" or role == "guest":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Guest sessions cannot access Host or Admin resources.",
        )

    if token_type != "access" or not sub:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type. Access token required.",
        )

    try:
        user_id = uuid.UUID(str(sub))
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed token subject identifier.",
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

    token_rev = payload.get("rev")
    if token_rev is not None and token_rev != get_session_revision(user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired due to a credential update. Please log in again.",
        )
    if payload.get("session_revision", 0) != user.session_revision:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has been invalidated. Please log in again.",
        )

    return user


async def require_host(current_user: User = Depends(get_current_user)) -> User:
    """Guard allowing active Host or Admin accounts."""
    if current_user.role not in ("host", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Host privileges required to access this resource.",
        )
    return current_user


async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Guard strictly allowing active Admin accounts only."""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required to access this resource.",
        )
    return current_user


async def require_guest(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> GuestPrincipal:
    """Guard validating a scoped ephemeral Guest JWT session token."""
    token = _extract_bearer_token(credentials)
    try:
        payload = decode_jwt_token(token)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired guest session token.",
        )

    if payload.get("type") != "guest" or payload.get("role") != "guest":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="A valid Guest session token is required for this operation.",
        )

    guest_id = payload.get("sub")
    event_id = payload.get("event_id")
    nickname = payload.get("nickname")

    if not guest_id or not event_id or not nickname:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Guest token is missing required session claims.",
        )

    return GuestPrincipal(
        guest_id=str(guest_id),
        event_id=str(event_id),
        nickname=str(nickname),
        role="guest",
    )


async def require_photo_album_actor(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> PhotoAlbumActor:
    """Authenticate either an existing Guest session or a Host/Admin access token."""
    token = _extract_bearer_token(credentials)
    try:
        payload = decode_jwt_token(token)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        )

    if payload.get("type") == "guest" or payload.get("role") == "guest":
        guest = await require_guest(credentials)
        return PhotoAlbumActor(guest=guest)

    user = await get_current_user(credentials, db)
    if user.role not in ("host", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Host privileges required to access this resource.",
        )
    return PhotoAlbumActor(user=user)


async def get_optional_actor(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> PhotoAlbumActor:
    """
    Optionally authenticate a Guest session or Host/Admin access token.

    Returns an empty ``PhotoAlbumActor()`` when no Bearer header is provided or
    when the token is invalid/expired so frictionless guest flows (such as AI
    Concept Advisor) degrade safely to system-only assets without leaking
    private host assets.
    """
    if (
        not credentials
        or credentials.scheme.lower() != "bearer"
        or not credentials.credentials
    ):
        return PhotoAlbumActor()

    try:
        payload = decode_jwt_token(credentials.credentials)
    except JWTError:
        return PhotoAlbumActor()

    if payload.get("type") == "guest" or payload.get("role") == "guest":
        try:
            guest = await require_guest(credentials)
            return PhotoAlbumActor(guest=guest)
        except HTTPException:
            return PhotoAlbumActor()

    try:
        user = await get_current_user(credentials, db)
        return PhotoAlbumActor(user=user)
    except HTTPException:
        return PhotoAlbumActor()
