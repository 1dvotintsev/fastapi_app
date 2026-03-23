from fastapi import Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db  # re-exported for routers
from app.integrations.firebase import verify_firebase_token
from app.models.user import User

__all__ = ["get_db", "get_current_user"]


async def get_current_user(
    authorization: str = Header(),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Extract Bearer token from Authorization header, verify with Firebase,
    and return the corresponding User (auto-creating on first login).
    """
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header format")

    token = authorization.removeprefix("Bearer ").strip()

    try:
        token_data = verify_firebase_token(token)
    except Exception as exc:
        raise HTTPException(status_code=401, detail=f"Invalid or expired token: {exc}") from exc

    from app.repositories import user_repo

    user = await user_repo.get_by_firebase_uid(db, token_data["uid"])
    if user is None:
        user = await user_repo.create_user(db, token_data["uid"], token_data["email"])

    return user
