from datetime import datetime

from pydantic import BaseModel


class ScheduleResponse(BaseModel):
    id: int
    plant_id: int
    care_type: str
    interval_days: int
    next_due: datetime
    season_coefficient: float

    model_config = {"from_attributes": True}


class ScheduleUpdate(BaseModel):
    interval_days: int | None = None


class TodayTaskResponse(BaseModel):
    schedule_id: int
    plant_id: int
    plant_nickname: str | None
    plant_photo_url: str | None
    care_type: str
    next_due: datetime
