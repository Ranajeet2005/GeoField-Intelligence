from datetime import datetime, timezone

from sqlalchemy import (
    String,
    Text,
    DateTime,
    Float,
    ForeignKey,
    JSON
)

from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Survey(Base):

    __tablename__ = "surveys"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    title: Mapped[str] = mapped_column(
        String(180),
        nullable=False
    )

    survey_type: Mapped[str] = mapped_column(
        String(80),
        default="general"
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    latitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    longitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="submitted"
    )

    extra_data: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True
    )

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id"),
        nullable=False
    )

    submitted_by_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    project = relationship(
        "Project",
        back_populates="surveys"
    )