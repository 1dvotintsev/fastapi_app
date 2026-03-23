from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


async def get_by_firebase_uid(db: AsyncSession, uid: str) -> User | None:
    result = await db.execute(select(User).where(User.firebase_uid == uid))
    return result.scalar_one_or_none()


async def create_user(db: AsyncSession, firebase_uid: str, email: str) -> User:
    user = User(firebase_uid=firebase_uid, email=email)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def update_profile(db: AsyncSession, user_id: int, data: dict) -> User:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one()
    for key, value in data.items():
        setattr(user, key, value)
    await db.commit()
    await db.refresh(user)
    return user
