"""
Сервис AI-консультанта на базе YandexGPT.
Полный RAG-пайплайн с rate limiting через Redis.
"""

from datetime import UTC, datetime

import redis.asyncio as aioredis
from qdrant_client import AsyncQdrantClient
from qdrant_client.http import models as qdrant_models
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai_engine.guardrails import anonymize_query, check_red_flags, check_response_safety
from app.ai_engine.prompts import SYSTEM_PROMPT
from app.ai_engine.yandex_client import yandex_client
from app.core.config import get_settings
from app.core.exceptions import AIServiceException, RateLimitException
from app.core.logging import get_logger
from app.db.repositories.child_repo import ChildRepository
from app.models.chat import ChatMessage
from app.schemas.ai import AIChatRequest, AIChatResponse

settings = get_settings()
logger = get_logger(__name__)


class AIService:
    def __init__(self, session: AsyncSession, user_id: int, is_premium: bool = False):
        self.session = session
        self.user_id = user_id
        self.is_premium = is_premium

        self.qdrant_client = AsyncQdrantClient(url=settings.QDRANT_URL)
        self.redis = aioredis.from_url(settings.REDIS_URL)

        self.collection_name = settings.QDRANT_COLLECTION
        self.daily_limit = (
            settings.PREMIUM_TIER_DAILY_LIMIT if is_premium else settings.FREE_TIER_DAILY_LIMIT
        )

    async def _check_rate_limit(self) -> None:
        today = datetime.now(UTC).strftime("%Y-%m-%d")
        key = f"rate_limit:{self.user_id}:{today}"

        count = await self.redis.get(key)
        current_count = int(count) if count else 0

        if current_count >= self.daily_limit:
            raise RateLimitException(
                detail=f"Достигнут дневной лимит ({self.daily_limit}). Оформите Premium."
            )

        pipe = self.redis.pipeline()
        pipe.incr(key)
        pipe.expire(key, 60 * 60 * 25)
        await pipe.execute()

    async def _retrieve_context(
        self, query: str, child_age_months: int | None = None, limit: int = 5
    ) -> list[dict]:
        """Поиск релевантных фрагментов через Qdrant + YandexGPT embeddings."""

        # Mock-режим для тестов
        if settings.USE_MOCK_AI:
            return [
                {
                    "text": "Mock-контекст для разработки",
                    "title": "Mock статья",
                    "source": "Mock",
                    "score": 0.95,
                }
            ]

        # Получаем эмбеддинг запроса через YandexGPT
        query_embedding = await yandex_client.get_embedding(query)

        # Фильтр по возрасту
        search_filter = None
        if child_age_months is not None:
            search_filter = qdrant_models.Filter(
                should=[
                    qdrant_models.FieldCondition(
                        key="age_range",
                        match=qdrant_models.MatchAny(any=["0-36", "0-12", "0-24"]),
                    ),
                ]
            )

        # ИСПРАВЛЕНО: query_points вместо устаревшего search (qdrant-client 1.14+)
        response = await self.qdrant_client.query_points(
            collection_name=self.collection_name,
            query=query_embedding,
            query_filter=search_filter,
            limit=limit,
            with_payload=True,
        )

        return [
            {
                "text": (hit.payload or {}).get("text", ""),
                "title": (hit.payload or {}).get("title"),
                "source": (hit.payload or {}).get("source"),
                "score": hit.score,
            }
            for hit in response.points
        ]

    async def _get_recent_history(self, limit: int = 3) -> list[dict]:
        result = await self.session.execute(
            select(ChatMessage)
            .where(ChatMessage.user_id == self.user_id)
            .order_by(ChatMessage.created_at.desc())
            .limit(limit * 2)
        )
        messages = list(reversed(result.scalars().all()))
        return [{"role": msg.role, "content": msg.content} for msg in messages]

    async def _save_message(self, role: str, content: str, child_id: int | None = None) -> None:
        message = ChatMessage(
            user_id=self.user_id,
            child_id=child_id,
            role=role,
            content=content,
        )
        self.session.add(message)
        await self.session.flush()

    async def _get_child_age_months(self, child_id: int | None) -> int | None:
        if child_id is None:
            return None

        child_repo = ChildRepository(self.session)
        child = await child_repo.get_by_id_and_parent(child_id, self.user_id)
        if child is None:
            return None

        today = datetime.now(UTC).date()
        return (today.year - child.birth_date.year) * 12 + (today.month - child.birth_date.month)

    async def ask(self, data: AIChatRequest) -> AIChatResponse:
        """Полный цикл обработки вопроса."""

        # 1. Rate limit
        await self._check_rate_limit()

        # 2. Red flags
        if check_red_flags(data.question):
            warning_msg = (
                "⚠️ Я заметил симптомы, требующие очной консультации специалиста. "
                "Пожалуйста, обратитесь к педиатру."
            )
            await self._save_message("user", data.question, data.child_id)
            await self._save_message("assistant", warning_msg, data.child_id)
            await self.session.commit()
            return AIChatResponse(answer=warning_msg, sources=[], is_red_flag=True)

        # 3. Анонимизация
        safe_query = anonymize_query(data.question)

        # 4. Получение возраста ребёнка
        child_age_months = await self._get_child_age_months(data.child_id)

        # 5. Контекст из Qdrant
        try:
            context_chunks = await self._retrieve_context(safe_query, child_age_months)
        except Exception as e:
            logger.error("Ошибка поиска в Qdrant", error=str(e))
            raise AIServiceException(detail="Не удалось найти информацию") from e

        context_text = "\n\n---\n\n".join([c["text"] for c in context_chunks])
        sources = list({c.get("title", "") for c in context_chunks if c.get("title")})

        # 6. Mock-режим
        if settings.USE_MOCK_AI:
            age_info = f" (возраст: {child_age_months} мес)" if child_age_months else ""
            answer = (
                f"Это mock-ответ{age_info}. В продакшене здесь будет "
                f"персонализированный ответ на основе YandexGPT.\n\n"
                f"Ваш вопрос: {data.question}"
            )
            await self._save_message("user", data.question, data.child_id)
            await self._save_message("assistant", answer, data.child_id)
            await self.session.commit()
            return AIChatResponse(answer=answer, sources=sources, is_red_flag=False)

        # 7. Формируем сообщения для YandexGPT
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        if child_age_months is not None:
            messages.append(
                {
                    "role": "system",
                    "content": f"Возраст ребёнка: {child_age_months} месяцев.",
                }
            )

        messages.append(
            {
                "role": "system",
                "content": f"Информация из проверенных источников:\n\n{context_text}",
            }
        )

        history = await self._get_recent_history(limit=3)
        messages.extend(history)
        messages.append({"role": "user", "content": safe_query})

        # 8. Генерация через YandexGPT
        try:
            answer, total_tokens = await yandex_client.generate_completion(
                messages=messages,
                temperature=0.3,
                max_tokens=800,
            )
        except Exception as e:
            logger.error("Ошибка YandexGPT", error=str(e))
            raise AIServiceException(detail="AI-сервис временно недоступен") from e

        # 9. Проверка безопасности
        if not check_response_safety(answer):
            logger.warning("Небезопасный ответ от AI, заменяем")
            answer = (
                "Я не могу дать уверенный ответ. " "Пожалуйста, проконсультируйтесь с педиатром."
            )

        # 10. Сохранение истории
        await self._save_message("user", data.question, data.child_id)
        await self._save_message("assistant", answer, data.child_id)
        await self.session.commit()

        logger.info(
            "AI-ответ сгенерирован",
            user_id=self.user_id,
            tokens=total_tokens,
            sources_count=len(sources),
        )

        return AIChatResponse(answer=answer, sources=sources, is_red_flag=False)
