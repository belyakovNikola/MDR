from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.child import Child


class DiaryEntry(TimestampMixin, Base):
    """Таблица записей дневника."""

    __tablename__ = "diary_entries"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    child_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("children.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Тип записи: достижение, заметка, фото
    category: Mapped[str] = mapped_column(String(50), nullable=False, default="note")
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Связь
    child: Mapped["Child"] = relationship("Child", back_populates="diary_entries")

    def __repr__(self) -> str:
        return f"<DiaryEntry(id={self.id}, child_id={self.child_id}, title={self.title})>"
