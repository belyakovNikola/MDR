from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user_id
from app.db.session import get_db
from app.schemas.child import ChildCreate, ChildResponse, ChildUpdate
from app.services.child_service import ChildService

router = APIRouter(prefix="/children", tags=["Дети"])


@router.post("/", response_model=ChildResponse, status_code=201)
async def create_child(
    data: ChildCreate,
    user_id: Annotated[int, Depends(get_current_user_id)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    service = ChildService(db)
    return await service.create_child(user_id, data)


@router.get("/", response_model=list[ChildResponse])
async def list_children(
    user_id: Annotated[int, Depends(get_current_user_id)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    service = ChildService(db)
    return await service.list_children(user_id)


@router.get("/{child_id}", response_model=ChildResponse)
async def get_child(
    child_id: int,
    user_id: Annotated[int, Depends(get_current_user_id)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    service = ChildService(db)
    return await service.get_child(child_id, user_id)


@router.patch("/{child_id}", response_model=ChildResponse)
async def update_child(
    child_id: int,
    data: ChildUpdate,
    user_id: Annotated[int, Depends(get_current_user_id)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    service = ChildService(db)
    return await service.update_child(child_id, user_id, data)


@router.delete("/{child_id}", status_code=204)
async def delete_child(
    child_id: int,
    user_id: Annotated[int, Depends(get_current_user_id)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    service = ChildService(db)
    return await service.delete_child(child_id, user_id)
