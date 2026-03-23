from datetime import datetime

from pydantic import BaseModel


class EventCreate(BaseModel):
    care_type: str
    performed_at: datetime | None = None
    notes: str | None = None
    photo_url: str | None = None


class EventResponse(BaseModel):
    id: int
    plant_id: int
    care_type: str
    performed_at: datetime
    notes: str | None
    photo_url: str | None

    model_config = {"from_attributes": True}
