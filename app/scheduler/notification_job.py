import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.integrations.firebase import send_push
from app.models.care_schedule import CareSchedule
from app.models.plant import Plant
from app.repositories import schedule_repo

logger = logging.getLogger(__name__)

_CARE_TYPE_VERBS = {
    "water": "полить",
    "fertilize": "подкормить",
    "repot": "пересадить",
}


async def check_and_send_notifications(db: AsyncSession) -> None:
    """Query overdue, un-notified schedules and send FCM push to each plant's owner.

    Marks each schedule as notified=True after a successful (or skipped) attempt
    so the job stays idempotent on re-runs within the same 15-minute window.
    """
    now = datetime.now(timezone.utc)

    result = await db.execute(
        select(CareSchedule)
        .where(
            CareSchedule.next_due <= now,
            CareSchedule.notified == False,  # noqa: E712
            CareSchedule.is_active == True,   # noqa: E712
        )
        .options(
            selectinload(CareSchedule.plant).selectinload(Plant.user)
        )
    )
    schedules = result.scalars().all()

    sent = 0
    for schedule in schedules:
        plant = schedule.plant
        user = plant.user

        if not user.device_token:
            await schedule_repo.mark_notified(db, schedule.id)
            continue

        verb = _CARE_TYPE_VERBS.get(schedule.care_type, "обслужить")
        plant_name = plant.nickname or "растение"
        body = f"Пора {verb} {plant_name}"

        send_push(user.device_token, "PlantCare", body)
        await schedule_repo.mark_notified(db, schedule.id)
        sent += 1

    if schedules:
        logger.info(
            "Notification job: checked %d schedules, sent %d pushes.",
            len(schedules),
            sent,
        )
