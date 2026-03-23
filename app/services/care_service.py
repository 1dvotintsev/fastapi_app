from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.plant import Plant
from app.models.plant_species import PlantSpecies
from app.models.user import User
from app.repositories import event_repo, schedule_repo


def get_season_coefficient(location: str | None) -> float:
    """Return seasonal watering coefficient based on the current month.

    Assumes Northern Hemisphere:
    - Winter (Dec–Feb): 1.5  — water less often
    - Spring (Mar–May): 1.0  — normal
    - Summer (Jun–Aug): 0.7  — water more often
    - Autumn (Sep–Nov): 1.0  — normal
    """
    month = datetime.now().month
    if month in (12, 1, 2):
        return 1.5
    elif month in (6, 7, 8):
        return 0.7
    return 1.0


async def complete_schedule(
    db: AsyncSession, schedule_id: int, user: User
) -> dict:
    """Mark a care schedule as completed.

    Creates a CareEvent, recalculates next_due with seasonal coefficient,
    updates the schedule, and returns {event_id, next_due}.
    """
    schedule = await schedule_repo.get_by_id(db, schedule_id)
    if schedule is None:
        raise ValueError(f"Schedule {schedule_id} not found")

    # Load plant with species for interval calculation
    result = await db.execute(
        select(Plant)
        .where(Plant.id == schedule.plant_id)
        .options(selectinload(Plant.species))
    )
    plant = result.scalar_one()

    now = datetime.now(timezone.utc)

    event = await event_repo.create(
        db,
        {
            "plant_id": plant.id,
            "schedule_id": schedule_id,
            "care_type": schedule.care_type,
            "performed_at": now,
        },
    )

    coeff = get_season_coefficient(user.location)
    next_due = now + timedelta(days=int(schedule.interval_days * coeff))
    await schedule_repo.update_next_due(db, schedule_id, next_due, coeff)

    return {"event_id": event.id, "next_due": next_due}


async def snooze_schedule(db: AsyncSession, schedule_id: int) -> dict:
    """Postpone a schedule by one day without creating an event."""
    schedule = await schedule_repo.get_by_id(db, schedule_id)
    if schedule is None:
        raise ValueError(f"Schedule {schedule_id} not found")

    next_due = schedule.next_due + timedelta(days=1)
    await schedule_repo.update_next_due(
        db, schedule_id, next_due, schedule.season_coefficient
    )
    return {"next_due": next_due}


async def create_initial_schedules(
    db: AsyncSession,
    plant_id: int,
    species: PlantSpecies,
    user_location: str | None,
) -> list:
    """Create the three initial care schedules (water/fertilize/repot) for a new plant."""
    coeff = get_season_coefficient(user_location)
    return await schedule_repo.create_for_plant(db, plant_id, species, coeff)
