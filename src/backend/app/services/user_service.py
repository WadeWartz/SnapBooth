from datetime import datetime, timezone
from fastapi import HTTPException, status
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.models.password_reset import PasswordResetToken
from app.models.user import User
from app.schemas.user import ChangePasswordRequest, UserRead, UserUpdate


async def update_user_profile(
    db: AsyncSession,
    user: User,
    payload: UserUpdate,
) -> UserRead:
    """Update authenticated Host or Admin profile fields."""
    update_fields = payload.model_dump(exclude_unset=True)

    if "full_name" in update_fields and update_fields["full_name"] is not None:
        user.full_name = update_fields["full_name"]

    if "avatar_url" in update_fields:
        user.avatar_url = update_fields["avatar_url"]

    if "contact_info" in update_fields:
        user.contact_info = update_fields["contact_info"]

    user.updated_at = datetime.now(timezone.utc)
    await db.flush()
    await db.refresh(user)
    return UserRead.model_validate(user)


async def change_user_password(
    db: AsyncSession,
    user: User,
    payload: ChangePasswordRequest,
) -> None:
    """Change authenticated user's password after verifying current password."""
    if user.hashed_password is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account was created via Google Sign-In and has no local password. Use the forgot-password flow to set an initial password.",
        )

    if not verify_password(payload.current_password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    now = datetime.now(timezone.utc)
    user.hashed_password = hash_password(payload.new_password)
    user.updated_at = now
    await db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        )
        .values(used_at=now)
    )
    await db.flush()
