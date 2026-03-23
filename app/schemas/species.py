from pydantic import BaseModel


class SpeciesResponse(BaseModel):
    id: int
    common_name: str
    scientific_name: str | None
    family: str | None
    water_interval_days: int
    fertilize_interval_days: int | None
    repot_interval_months: int | None
    light_requirement: str | None
    temperature_min: float | None
    temperature_max: float | None
    description: str | None
    care_tips: dict
    image_url: str | None = None

    model_config = {"from_attributes": True}


class SpeciesSearch(BaseModel):
    query: str | None = None
