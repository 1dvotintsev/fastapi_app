from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class CareSchedule(Base):
    __tablename__ = "care_schedules"
    __table_args__ = (
        Index(
            "ix_care_schedules_next_due_notified_active",
            "next_due",
            "notified",
            "is_active",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    plant_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("plants.id"), nullable=False
    )
    care_type: Mapped[str] = mapped_column(String(20), nullable=False)
    interval_days: Mapped[int] = mapped_column(Integer, nullable=False)
    next_due: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    season_coefficient: Mapped[float] = mapped_column(
        Float, default=1.0, server_default="1.0"
    )
    notified: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    plant: Mapped["Plant"] = relationship("Plant", back_populates="care_schedules")
    care_events: Mapped[list["CareEvent"]] = relationship(
        "CareEvent", back_populates="schedule"
    )
