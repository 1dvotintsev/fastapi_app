from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db
from app.models.care_event import CareEvent
from app.models.user import User
from app.repositories import plant_repo, schedule_repo
from app.schemas.schedule import ScheduleResponse, ScheduleUpdate, TodayTaskResponse
from app.services.care_service import complete_schedule, snooze_schedule

router = APIRouter(prefix="/schedule", tags=["schedule"])


@router.get("/today", response_model=list[TodayTaskResponse])
async def get_today_tasks(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[TodayTaskResponse]:
    """Return all care tasks due today (or overdue) for the current user."""
    schedules = await schedule_repo.get_today_tasks(db, current_user.id)
    return [
        TodayTaskResponse(
            schedule_id=s.id,
            plant_id=s.plant_id,
            plant_nickname=s.plant.nickname,
            plant_photo_url=s.plant.photo_url,
            care_type=s.care_type,
            next_due=s.next_due,
        )
        for s in schedules
    ]


@router.post("/{schedule_id}/complete")
async def complete_task(
    schedule_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Mark a care task as done, log a CareEvent, and recalculate next_due."""
    try:
        return await complete_schedule(db, schedule_id, current_user)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{schedule_id}/snooze")
async def snooze_task(
    schedule_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Postpone a care task by one day."""
    try:
        return await snooze_schedule(db, schedule_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.put("/{schedule_id}", response_model=ScheduleResponse)
async def update_schedule(
    schedule_id: int,
    data: ScheduleUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update the care interval for a specific plant schedule and recalculate next_due."""
    schedule = await schedule_repo.get_by_id(db, schedule_id)
    if schedule is None:
        raise HTTPException(status_code=404, detail="Schedule not found")

    plant = await plant_repo.get_by_id(db, schedule.plant_id)
    if plant is None or plant.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Schedule not found")

    if data.interval_days is not None and data.interval_days > 0:
        schedule.interval_days = data.interval_days

        latest_result = await db.execute(
            select(CareEvent)
            .where(
                CareEvent.plant_id == schedule.plant_id,
                CareEvent.care_type == schedule.care_type,
            )
            .order_by(CareEvent.performed_at.desc())
            .limit(1)
        )
        latest_event = latest_result.scalar_one_or_none()
        base_date = latest_event.performed_at if latest_event else datetime.now(timezone.utc)

        schedule.next_due = base_date + timedelta(
            days=int(schedule.interval_days * schedule.season_coefficient)
        )
        schedule.notified = False
        db.add(schedule)
        await db.commit()
        await db.refresh(schedule)

    return schedule
