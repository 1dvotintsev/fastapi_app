from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.care_schedule import CareSchedule
from app.models.plant import Plant
from app.models.plant_species import PlantSpecies


async def get_today_tasks(db: AsyncSession, user_id: int) -> list[CareSchedule]:
    """Return all active schedules due today or earlier for this user's plants."""
    end_of_today = datetime.now(timezone.utc).replace(hour=23, minute=59, second=59)
    result = await db.execute(
        select(CareSchedule)
        .join(CareSchedule.plant)
        .where(
            Plant.user_id == user_id,
            CareSchedule.next_due <= end_of_today,
            CareSchedule.is_active == True,  # noqa: E712
        )
        .options(selectinload(CareSchedule.plant))
    )
    return list(result.scalars().all())


async def get_by_id(db: AsyncSession, schedule_id: int) -> CareSchedule | None:
    result = await db.execute(
        select(CareSchedule).where(CareSchedule.id == schedule_id)
    )
    return result.scalar_one_or_none()


async def create_for_plant(
    db: AsyncSession,
    plant_id: int,
    species: PlantSpecies,
    season_coeff: float,
) -> list[CareSchedule]:
    """Create water/fertilize/repot schedules for a newly added plant."""
    now = datetime.now(timezone.utc)

    schedules_data = [
        {
            "care_type": "water",
            "interval_days": species.water_interval_days,
            "next_due": now + timedelta(
                days=int(species.water_interval_days * season_coeff)
            ),
        },
        {
            "care_type": "fertilize",
            "interval_days": species.fertilize_interval_days or 30,
            "next_due": now + timedelta(
                days=int((species.fertilize_interval_days or 30) * season_coeff)
            ),
        },
        {
            "care_type": "repot",
            "interval_days": (species.repot_interval_months or 12) * 30,
            "next_due": now + timedelta(days=(species.repot_interval_months or 12) * 30),
        },
    ]

    schedules = []
    for data in schedules_data:
        schedule = CareSchedule(
            plant_id=plant_id,
            season_coefficient=season_coeff,
            **data,
        )
        db.add(schedule)
        schedules.append(schedule)

    await db.commit()
    for s in schedules:
        await db.refresh(s)
    return schedules


async def update_next_due(
    db: AsyncSession,
    schedule_id: int,
    next_due: datetime,
    coeff: float,
) -> CareSchedule:
    result = await db.execute(
        select(CareSchedule).where(CareSchedule.id == schedule_id)
    )
    schedule = result.scalar_one()
    schedule.next_due = next_due
    schedule.season_coefficient = coeff
    schedule.notified = False
    await db.commit()
    await db.refresh(schedule)
    return schedule


async def mark_notified(db: AsyncSession, schedule_id: int) -> None:
    result = await db.execute(
        select(CareSchedule).where(CareSchedule.id == schedule_id)
    )
    schedule = result.scalar_one()
    schedule.notified = True
    await db.commit()


async def deactivate_for_plant(db: AsyncSession, plant_id: int) -> None:
    result = await db.execute(
        select(CareSchedule).where(CareSchedule.plant_id == plant_id)
    )
    for schedule in result.scalars().all():
        schedule.is_active = False
    await db.commit()
