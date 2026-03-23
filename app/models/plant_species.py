from sqlalchemy import Float, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PlantSpecies(Base):
    __tablename__ = "plant_species"

    id: Mapped[int] = mapped_column(primary_key=True)
    common_name: Mapped[str] = mapped_column(String(200), nullable=False)
    scientific_name: Mapped[str | None] = mapped_column(String(200))
    family: Mapped[str | None] = mapped_column(String(100))
    water_interval_days: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="7"
    )
    fertilize_interval_days: Mapped[int | None] = mapped_column(
        Integer, server_default="30"
    )
    repot_interval_months: Mapped[int | None] = mapped_column(
        Integer, server_default="12"
    )
    light_requirement: Mapped[str | None] = mapped_column(String(20))
    temperature_min: Mapped[float | None] = mapped_column(Float)
    temperature_max: Mapped[float | None] = mapped_column(Float)
    description: Mapped[str | None] = mapped_column(Text)
    care_tips: Mapped[dict] = mapped_column(JSONB, server_default="{}")
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    plants: Mapped[list["Plant"]] = relationship("Plant", back_populates="species")
