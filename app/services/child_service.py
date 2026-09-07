from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException
from app.db.repositories.child_repo import ChildRepository
from app.models.child import Child
from app.schemas.child import ChildCreate, ChildResponse, ChildUpdate


class ChildService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.child_repo = ChildRepository(session)

    async def create_child(self, parent_id: int, data: ChildCreate) -> ChildResponse:
        child = Child(
            parent_id=parent_id,
            name=data.name,
            birth_date=data.birth_date,
            gender=data.gender,
            notes=data.notes,
        )

        child = await self.child_repo.create(child)
        await self.session.commit()

        return ChildResponse.model_validate(child)

    async def list_children(self, parent_id: int) -> list[ChildResponse]:
        children = await self.child_repo.get_by_parent(parent_id)
        return [ChildResponse.model_validate(c) for c in children]

    async def get_child(self, child_id: int, parent_id: int) -> ChildResponse:
        child = await self.child_repo.get_by_id_and_parent(child_id, parent_id)
        if child is None:
            raise NotFoundException(detail="Ребенок не найден")

        return ChildResponse.model_validate(child)

    async def update_child(self, child_id: int, parent_id: int, data: ChildUpdate) -> ChildResponse:
        child = await self.child_repo.get_by_id_and_parent(child_id, parent_id)

        if child is None:
            raise NotFoundException(detail="Ребенок не найден")

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(child, field, value)

        child = await self.child_repo.update(child)
        await self.session.commit()

        return ChildResponse.model_validate(child)

    async def delete_child(self, child_id: int, parent_id: int) -> None:
        child = await self.child_repo.get_by_id_and_parent(child_id, parent_id)

        if child is None:
            raise NotFoundException(detail="Ребенок не найден")

        await self.child_repo.delete(child)
        await self.session.commit()
