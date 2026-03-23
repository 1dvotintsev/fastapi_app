from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.room import Room


async def get_user_rooms(db: AsyncSession, user_id: int) -> list[Room]:
    result = await db.execute(select(Room).where(Room.user_id == user_id))
    return list(result.scalars().all())


async def get_by_id(db: AsyncSession, room_id: int) -> Room | None:
    result = await db.execute(select(Room).where(Room.id == room_id))
    return result.scalar_one_or_none()


async def create(db: AsyncSession, user_id: int, data: dict) -> Room:
    room = Room(user_id=user_id, **data)
    db.add(room)
    await db.commit()
    await db.refresh(room)
    return room


async def update(db: AsyncSession, room_id: int, data: dict) -> Room:
    result = await db.execute(select(Room).where(Room.id == room_id))
    room = result.scalar_one()
    for key, value in data.items():
        setattr(room, key, value)
    await db.commit()
    await db.refresh(room)
    return room


async def delete(db: AsyncSession, room_id: int) -> None:
    result = await db.execute(select(Room).where(Room.id == room_id))
    room = result.scalar_one()
    await db.delete(room)
    await db.commit()
