from datetime import datetime

from pydantic import BaseModel


class UserProfile(BaseModel):
    """Request body for POST /auth/profile."""

    name: str | None = None
    location: str | None = None
    experience_level: str | None = None


class UserResponse(BaseModel):
    id: int
    email: str
    name: str | None
    location: str | None
    experience_level: str
    avatar_url: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
