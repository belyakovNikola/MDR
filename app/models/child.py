from datetime import date
from enum import Enum as PyEnum
from typing import TYPE_CHECKING

from sqlalchemy import Date, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.diary import DiaryEntry
    from app.models.user import User


class Gender(str, PyEnum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"


class Child(TimestampMixin, Base):
    __tablename__ = "children"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    parent_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    birth_date: Mapped[date] = mapped_column(Date, nullable=False)
    gender: Mapped[Gender] = mapped_column(Enum(Gender), default=Gender.OTHER)

    # Особенности развития (для персонализации ИИ)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Связи
    # ВАЖНО: back_populates="children" (множественное число) — ссылается на свойство в User
    parent: Mapped["User"] = relationship("User", back_populates="children")

    diary_entries: Mapped[list["DiaryEntry"]] = relationship(
        "DiaryEntry",
        back_populates="child",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Child(id={self.id}, name={self.name}, parent_id={self.parent_id})>"
