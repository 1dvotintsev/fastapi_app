from datetime import date, datetime

from pydantic import BaseModel

from app.schemas.room import RoomResponse
from app.schemas.schedule import ScheduleResponse
from app.schemas.species import SpeciesResponse


class PlantCreate(BaseModel):
    species_id: int
    room_id: int | None = None
    nickname: str | None = None
    pot_type: str | None = None
    soil_type: str | None = None
    acquired_date: date | None = None


class PlantUpdate(BaseModel):
    room_id: int | None = None
    nickname: str | None = None
    pot_type: str | None = None
    soil_type: str | None = None


class PlantResponse(BaseModel):
    id: int
    user_id: int
    species_id: int
    room_id: int | None
    nickname: str | None
    pot_type: str | None
    soil_type: str | None
    acquired_date: date | None
    photo_url: str | None
    is_active: bool
    created_at: datetime
    species: SpeciesResponse
    room: RoomResponse | None
    care_schedules: list[ScheduleResponse] = []

    model_config = {"from_attributes": True}


class PlantListItem(BaseModel):
    id: int
    nickname: str | None
    photo_url: str | None
    species_common_name: str
    species_image_url: str | None = None
    next_water_due: datetime | None = None


class PlantIdentifyRequest(BaseModel):
    image_base64: str


class PlantIdentifyResponse(BaseModel):
    plant: PlantResponse
    species: SpeciesResponse
    schedules: list[ScheduleResponse]
