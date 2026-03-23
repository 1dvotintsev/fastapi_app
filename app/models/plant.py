from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Plant(Base):
    __tablename__ = "plants"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    species_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("plant_species.id"), nullable=False
    )
    room_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("rooms.id"))
    nickname: Mapped[str | None] = mapped_column(String(100))
    pot_type: Mapped[str | None] = mapped_column(String(50))
    soil_type: Mapped[str | None] = mapped_column(String(50))
    acquired_date: Mapped[date | None] = mapped_column(Date)
    photo_url: Mapped[str | None] = mapped_column(String(500))
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    user: Mapped["User"] = relationship("User", back_populates="plants")
    species: Mapped["PlantSpecies"] = relationship("PlantSpecies", back_populates="plants")
    room: Mapped["Room | None"] = relationship("Room", back_populates="plants")
    care_schedules: Mapped[list["CareSchedule"]] = relationship(
        "CareSchedule", back_populates="plant"
    )
    care_events: Mapped[list["CareEvent"]] = relationship(
        "CareEvent", back_populates="plant"
    )
    photos: Mapped[list["Photo"]] = relationship("Photo", back_populates="plant")
