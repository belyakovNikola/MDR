from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user_id
from app.db.repositories.user_repo import UserRepository
from app.db.session import get_db
from app.models.chat import ChatMessage
from app.schemas.ai import AIChatRequest, AIChatResponse
from app.services.ai_service import AIService

router = APIRouter(prefix="/ai", tags=["AI Консультант"])


@router.post("/ask", response_model=AIChatResponse)
async def ask_ai(
    data: AIChatRequest,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Задать вопрос AI-консультанту (YandexGPT)."""
    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(user_id)

    service = AIService(
        session=db,
        user_id=user_id,
        is_premium=user.is_premium if user else False,
    )
    return await service.ask(data)


@router.get("/history", response_model=list[dict])
async def get_chat_history(
    limit: int = Query(20, ge=1, le=100),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Получить историю чата."""
    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.user_id == user_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(limit)
    )
    messages = list(reversed(result.scalars().all()))

    return [
        {
            "id": msg.id,
            "role": msg.role,
            "content": msg.content,
            "child_id": msg.child_id,
            "created_at": msg.created_at.isoformat(),
        }
        for msg in messages
    ]
