from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user_id
from app.db.session import get_db
from app.schemas.diary import DiaryEntryCreate, DiaryEntryResponse
from app.services.diary_service import DiaryService

router = APIRouter(prefix="/diary", tags=["Дневник"])


@router.post("/", response_model=DiaryEntryResponse, status_code=201)
async def create_diary_entry(
    data: DiaryEntryCreate,
    user_id: Annotated[int, Depends(get_current_user_id)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    service = DiaryService(db)
    return await service.create_entry(user_id, data)


@router.get("/", response_model=list[DiaryEntryResponse])
async def list_diary_entries(
    user_id: Annotated[int, Depends(get_current_user_id)],
    db: Annotated[AsyncSession, Depends(get_db)],
    child_id: int | None = None,
):
    service = DiaryService(db)
    return await service.list_entries(user_id, child_id)
