from sqlalchemy import select

from app.db.repositories.base import BaseRepository
from app.models.diary import DiaryEntry


class DiaryRepository(BaseRepository[DiaryEntry]):
    model = DiaryEntry

    async def get_by_child(self, child_id: int, skip: int = 0, limit: int = 50) -> list[DiaryEntry]:
        result = await self.session.execute(
            select(DiaryEntry)
            .where(DiaryEntry.child_id == child_id)
            .order_by(DiaryEntry.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())
