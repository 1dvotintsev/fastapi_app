from fastapi import APIRouter, Depends, File, UploadFile
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.repositories import user_repo
from app.schemas.user import UserProfile, UserResponse


class DeviceTokenRequest(BaseModel):
    device_token: str

router = APIRouter(tags=["auth"])


@router.post("/auth/profile", response_model=UserResponse)
async def upsert_profile(
    profile: UserProfile,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Create or update the current user's profile fields."""
    data = profile.model_dump(exclude_none=True)
    if not data:
        return current_user
    return await user_repo.update_profile(db, current_user.id, data)


@router.get("/users/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)) -> User:
    """Return the authenticated user's profile."""
    return current_user


@router.post("/auth/device-token", status_code=200)
async def update_device_token(
    data: DeviceTokenRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Save or update FCM device token for push notifications."""
    current_user.device_token = data.device_token
    db.add(current_user)
    await db.commit()
    return {"status": "ok"}


@router.post("/auth/avatar", response_model=UserResponse)
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Upload or replace user avatar photo."""
    from app.integrations.s3_client import upload_photo

    contents = await file.read()
    url, _ = await upload_photo(contents, content_type=file.content_type or "image/jpeg")

    current_user.avatar_url = url
    db.add(current_user)
    await db.commit()
    await db.refresh(current_user)
    return current_user
