from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.care_event import CareEvent
from app.models.care_schedule import CareSchedule
from app.models.user import User
from app.repositories import event_repo, plant_repo
from app.schemas.event import EventCreate, EventResponse

router = APIRouter(prefix="/plants/{plant_id}/events", tags=["events"])


@router.get("", response_model=list[EventResponse])
async def get_events(
    plant_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list:
    """Return the care event journal for a plant (latest first)."""
    plant = await plant_repo.get_by_id(db, plant_id)
    if plant is None or plant.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Plant not found")
    return await event_repo.get_for_plant(db, plant_id)


@router.post("", response_model=EventResponse, status_code=201)
async def create_event(
    plant_id: int,
    data: EventCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add a manual care entry to a plant's event journal."""
    plant = await plant_repo.get_by_id(db, plant_id)
    if plant is None or plant.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Plant not found")

    event_data = data.model_dump()
    event_data["plant_id"] = plant_id
    if event_data.get("performed_at") is None:
        event_data["performed_at"] = datetime.now(timezone.utc)

    event = await event_repo.create(db, event_data)
    await _recalculate_schedule_after_event(db, plant_id, event)
    return event


async def _recalculate_schedule_after_event(
    db: AsyncSession, plant_id: int, event: CareEvent
) -> None:
    """Recalculate next_due for the matching active schedule based on the latest event."""
    result = await db.execute(
        select(CareSchedule).where(
            CareSchedule.plant_id == plant_id,
            CareSchedule.care_type == event.care_type,
            CareSchedule.is_active == True,  # noqa: E712
        )
    )
    schedule = result.scalar_one_or_none()
    if schedule is None:
        return

    latest_result = await db.execute(
        select(CareEvent)
        .where(
            CareEvent.plant_id == plant_id,
            CareEvent.care_type == event.care_type,
        )
        .order_by(CareEvent.performed_at.desc())
        .limit(1)
    )
    latest_event = latest_result.scalar_one_or_none()
    if latest_event is None:
        return

    schedule.next_due = latest_event.performed_at + timedelta(
        days=int(schedule.interval_days * schedule.season_coefficient)
    )
    schedule.notified = False
    db.add(schedule)
    await db.commit()
