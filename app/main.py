import logging
import logging.config
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import settings
from app.database import async_session_maker, engine

logging.config.dictConfig({
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {"format": "%(levelname)s [%(name)s] %(message)s"},
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "default",
        }
    },
    "root": {"level": "INFO", "handlers": ["console"]},
    # Keep uvicorn access logs at their own level
    "loggers": {
        "uvicorn.access": {"level": "WARNING"},
    },
})

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown."""
    # --- Startup ---

    # 1. Firebase Admin SDK
    from app.integrations.firebase import init_firebase
    init_firebase(settings.FIREBASE_CREDENTIALS_PATH)

    # 2. APScheduler — notification job every 15 minutes
    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    from app.scheduler.notification_job import check_and_send_notifications

    async def _run_notification_job() -> None:
        async with async_session_maker() as db:
            await check_and_send_notifications(db)

    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        _run_notification_job,
        trigger="interval",
        minutes=15,
        id="notification_job",
    )
    scheduler.start()
    logger.info("Scheduler started — notification job runs every 15 minutes.")

    yield

    # --- Shutdown ---
    scheduler.shutdown(wait=False)
    await engine.dispose()
    logger.info("Scheduler stopped, DB engine disposed.")


app = FastAPI(
    title="PlantCare API",
    version="0.3.0",
    description="Backend for plant care mobile application",
    lifespan=lifespan,
)


@app.get("/")
async def root():
    return {"status": "ok"}


from app.routers import auth, events, plants, rooms, schedule, species  # noqa: E402

app.include_router(auth.router)
app.include_router(species.router)
app.include_router(rooms.router)
app.include_router(plants.router)
app.include_router(schedule.router)
app.include_router(events.router)
