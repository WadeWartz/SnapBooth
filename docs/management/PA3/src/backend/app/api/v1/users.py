from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_admin, require_host
from app.core.responses import success_response
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import ChangePasswordRequest, UserRead, UserUpdate
from app.services import user_service

router = APIRouter(prefix="/users", tags=["Users & Profile"])


@router.get("/me", status_code=status.HTTP_200_OK)
async def get_my_profile(current_user: User = Depends(require_host)):
    """Retrieve the currently authenticated Host or Admin profile."""
    return success_response(
        data=UserRead.model_validate(current_user),
        message="Profile retrieved successfully",
    )


@router.patch("/me", status_code=status.HTTP_200_OK)
async def update_my_profile(
    payload: UserUpdate,
    current_user: User = Depends(require_host),
    db: AsyncSession = Depends(get_db),
):
    """Update display name, Cloudinary avatar_url, or contact_info."""
    updated = await user_service.update_user_profile(db, current_user, payload)
    return success_response(
        data=updated,
        message="Profile updated successfully",
    )


@router.post("/me/change-password", status_code=status.HTTP_200_OK)
async def change_my_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(require_host),
    db: AsyncSession = Depends(get_db),
):
    """Change the authenticated user's password after verifying current_password."""
    await user_service.change_user_password(db, current_user, payload)
    return success_response(
        data=None,
        message="Password changed successfully",
    )


@router.get("/admin-check", status_code=status.HTTP_200_OK)
async def verify_admin_access(current_admin: User = Depends(require_admin)):
    """Protected route strictly verifying Administrator role authorization."""
    return success_response(
        data={"admin_id": str(current_admin.id), "role": current_admin.role},
        message="Administrator access verified",
    )
