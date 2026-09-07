from sqlalchemy import select

from app.db.repositories.base import BaseRepository
from app.models.child import Child


class ChildRepository(BaseRepository[Child]):
    model = Child

    async def get_by_parent(self, parent_id: int, skip: int = 0, limit: int = 100) -> list[Child]:
        result = await self.session.execute(
            select(Child)
            .where(Child.parent_id == parent_id)
            .order_by(Child.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_id_and_parent(self, child_id: int, parent_id: int) -> Child | None:
        result = await self.session.execute(
            select(Child).where(Child.id == child_id, Child.parent_id == parent_id)
        )
        return result.scalar_one_or_none()
