from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException
from app.db.repositories.child_repo import ChildRepository
from app.db.repositories.diary_repo import DiaryRepository
from app.models.diary import DiaryEntry
from app.schemas.diary import DiaryEntryCreate, DiaryEntryResponse


class DiaryService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.diary_repo = DiaryRepository(session)
        self.child_repo = ChildRepository(session)

    async def create_entry(self, parent_id: int, data: DiaryEntryCreate) -> DiaryEntryResponse:
        """Создать запись в дневнике с проверкой прав доступа."""
        child = await self.child_repo.get_by_id_and_parent(data.child_id, parent_id)
        if child is None:
            raise NotFoundException(detail="Ребёнок не найден или нет доступа")

        entry = DiaryEntry(
            child_id=data.child_id,
            category=data.category,
            title=data.title,
            content=data.content,
        )

        entry = await self.diary_repo.create(entry)
        # Коммит делает get_db
        return DiaryEntryResponse.model_validate(entry)

    async def list_entries(
        self, parent_id: int, child_id: int | None = None
    ) -> list[DiaryEntryResponse]:
        """Получить записи дневника."""
        if child_id is not None:
            child = await self.child_repo.get_by_id_and_parent(child_id, parent_id)
            if child is None:
                raise NotFoundException(detail="Ребёнок не найден или нет доступа")

            entries = await self.diary_repo.get_by_child(child_id)
        else:
            children = await self.child_repo.get_by_parent(parent_id)
            entries = []
            for child in children:
                child_entries = await self.diary_repo.get_by_child(child.id)
                entries.extend(child_entries)

            entries.sort(key=lambda e: e.created_at, reverse=True)

        return [DiaryEntryResponse.model_validate(e) for e in entries]
