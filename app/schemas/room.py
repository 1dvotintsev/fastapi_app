from pydantic import BaseModel


class RoomCreate(BaseModel):
    name: str
    light_level: str | None = None
    window_direction: str | None = None
    notes: str | None = None


class RoomUpdate(BaseModel):
    name: str | None = None
    light_level: str | None = None
    window_direction: str | None = None
    notes: str | None = None


class RoomResponse(BaseModel):
    id: int
    user_id: int
    name: str
    light_level: str | None
    window_direction: str | None
    notes: str | None

    model_config = {"from_attributes": True}
