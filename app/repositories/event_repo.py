from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.care_event import CareEvent


async def get_for_plant(
    db: AsyncSession, plant_id: int, limit: int = 50
) -> list[CareEvent]:
    result = await db.execute(
        select(CareEvent)
        .where(CareEvent.plant_id == plant_id)
        .order_by(CareEvent.performed_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def create(db: AsyncSession, data: dict) -> CareEvent:
    event = CareEvent(**data)
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return event
