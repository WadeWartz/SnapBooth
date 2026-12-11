from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import require_guest
from app.core.responses import success_response
from app.db.session import get_db
from app.schemas.auth import (
    ForgotPasswordRequest,
    GoogleAuthRequest,
    GuestNicknameUpdateRequest,
    GuestPrincipal,
    GuestSessionRequest,
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    ResetPasswordRequest,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    """Register a new Host account."""
    result = await auth_service.register_host(db, payload)
    return success_response(
        data=result,
        message="Host account registered successfully",
        status_code=status.HTTP_201_CREATED,
    )


@router.post("/login", status_code=status.HTTP_200_OK)
async def login(
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    """Authenticate a Host or Admin using email and password."""
    result = await auth_service.authenticate_user(db, payload)
    return success_response(
        data=result,
        message="Login successful",
        status_code=status.HTTP_200_OK,
    )


@router.post("/refresh", status_code=status.HTTP_200_OK)
async def refresh_token(
    payload: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    """Exchange a valid refresh token for a fresh access token."""
    result = await auth_service.refresh_access_token(db, payload)
    return success_response(
        data=result,
        message="Access token refreshed successfully",
        status_code=status.HTTP_200_OK,
    )


@router.post("/google", status_code=status.HTTP_200_OK)
async def google_oauth_login(
    payload: GoogleAuthRequest,
    db: AsyncSession = Depends(get_db),
):
    """Sign in or auto-register a Host via Google OAuth 2.0 ID token."""
    result = await auth_service.authenticate_google_oauth(db, payload)
    return success_response(
        data=result,
        message="Google authentication successful",
        status_code=status.HTTP_200_OK,
    )


@router.post("/forgot-password", status_code=status.HTTP_200_OK)
async def forgot_password(
    payload: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    """Initiate a single-use password reset token without leaking account existence."""
    raw_token = await auth_service.initiate_password_reset(db, payload)
    data = {}
    is_production = (
        settings.APP_ENV.lower() == "production"
        or settings.ENVIRONMENT.lower() == "production"
    )
    if not is_production and raw_token is not None:
        data["dev_reset_token"] = raw_token

    return success_response(
        data=data,
        message="If that email is registered, a password reset link has been generated.",
        status_code=status.HTTP_200_OK,
    )


@router.post("/reset-password", status_code=status.HTTP_200_OK)
async def reset_password(
    payload: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    """Complete password reset using a valid single-use reset token."""
    await auth_service.complete_password_reset(db, payload)
    return success_response(
        data=None,
        message="Password has been reset successfully",
        status_code=status.HTTP_200_OK,
    )


@router.post("/guest", status_code=status.HTTP_201_CREATED)
async def create_guest_token(
    payload: GuestSessionRequest,
    db: AsyncSession = Depends(get_db),
):
    """Issue a zero-registration ephemeral Guest JWT scoped to a target event."""
    result = await auth_service.create_guest_session(payload, db=db)
    return success_response(
        data=result,
        message="Guest session initialized",
        status_code=status.HTTP_201_CREATED,
    )


@router.patch("/guest/nickname", status_code=status.HTTP_200_OK)
async def update_guest_nickname(
    payload: GuestNicknameUpdateRequest,
    current_guest: GuestPrincipal = Depends(require_guest),
    db: AsyncSession = Depends(get_db),
):
    """Update the guest's display nickname during an active session."""
    result = await auth_service.update_guest_nickname(current_guest, payload, db=db)
    return success_response(
        data=result,
        message="Guest nickname updated successfully",
        status_code=status.HTTP_200_OK,
    )
