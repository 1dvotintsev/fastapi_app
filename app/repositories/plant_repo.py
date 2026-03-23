from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.care_schedule import CareSchedule
from app.models.plant import Plant


async def get_user_plants(
    db: AsyncSession, user_id: int, room_id: int | None = None
) -> list[Plant]:
    """Return active plants for user, eagerly loading species, room and schedules."""
    stmt = (
        select(Plant)
        .where(Plant.user_id == user_id, Plant.is_active == True)  # noqa: E712
        .options(
            selectinload(Plant.species),
            selectinload(Plant.room),
            selectinload(Plant.care_schedules),
        )
    )
    if room_id is not None:
        stmt = stmt.where(Plant.room_id == room_id)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_by_id(db: AsyncSession, plant_id: int) -> Plant | None:
    result = await db.execute(
        select(Plant)
        .where(Plant.id == plant_id)
        .options(
            selectinload(Plant.species),
            selectinload(Plant.room),
            selectinload(Plant.care_schedules),
        )
    )
    return result.scalar_one_or_none()


async def create(db: AsyncSession, user_id: int, data: dict) -> Plant:
    plant = Plant(user_id=user_id, **data)
    db.add(plant)
    await db.commit()
    await db.refresh(plant)
    return plant


async def update(db: AsyncSession, plant_id: int, data: dict) -> Plant:
    result = await db.execute(select(Plant).where(Plant.id == plant_id))
    plant = result.scalar_one()
    for key, value in data.items():
        setattr(plant, key, value)
    await db.commit()
    # Re-fetch with relationships for response serialization
    updated = await get_by_id(db, plant_id)
    assert updated is not None
    return updated


async def soft_delete(db: AsyncSession, plant_id: int) -> None:
    """Set plant is_active=False and deactivate all its schedules."""
    result = await db.execute(select(Plant).where(Plant.id == plant_id))
    plant = result.scalar_one()
    plant.is_active = False

    schedules_result = await db.execute(
        select(CareSchedule).where(CareSchedule.plant_id == plant_id)
    )
    for schedule in schedules_result.scalars().all():
        schedule.is_active = False

    await db.commit()
