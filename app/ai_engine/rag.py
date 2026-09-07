from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Distance, VectorParams

from app.ai_engine.embeddings import get_embedding
from app.ai_engine.guardrails import anonymize_query, check_red_flags
from app.core.config import get_settings

settings = get_settings()


class RAGPipeline:
    """
    Класс, инкапсулирующий весь RAG-процесс.
    """

    def __init__(self) -> None:
        self.qdrant = AsyncQdrantClient(url=settings.QDRANT_URL)
        self.collection_name = settings.QDRANT_COLLECTION

    async def ensure_collection(self) -> None:
        """
        Создаёт коллекцию в Qdrant, если её ещё нет.
        Вызывается при старте приложения.
        """
        collections = await self.qdrant.get_collections()
        collection_names = [c.name for c in collections.collections]

        if self.collection_name not in collection_names:
            await self.qdrant.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=1536,  # Размерность для text-embedding-3-small
                    distance=Distance.COSINE,
                ),
            )

    async def retrieve(self, query: str, limit: int = 5) -> list[str]:
        """
        Ищет релевантные куски текста в базе знаний.
        Использует новый API qdrant-client (query_points).
        """
        query_embedding = await get_embedding(query)

        # Новый API qdrant-client 1.10+: query_points вместо search
        results = await self.qdrant.query_points(
            collection_name=self.collection_name,
            query=query_embedding,
            limit=limit,
        )

        # payload может быть None — обезопасили через (payload or {})
        return [(hit.payload or {}).get("text", "") for hit in results.points]

    async def generate(self, query: str, child_age_months: int | None = None) -> str:
        """
        Полный цикл: поиск контекста → генерация ответа → проверка безопасности.
        """
        # 1. Проверка на красные флаги
        if check_red_flags(query):
            return (
                "⚠️ Я заметил в вашем вопросе симптомы, которые требуют "
                "очной консультации специалиста. Пожалуйста, обратитесь к педиатру."
            )

        # 2. Анонимизация запроса
        safe_query = anonymize_query(query)

        # 3. Поиск контекста
        context_chunks = await self.retrieve(safe_query)

        # TODO (Шаг 5): Здесь будет вызов OpenAI с использованием контекста

        chunk_count = len(context_chunks)
        return f"[RAG Pipeline] Контекст найден ({chunk_count} фрагментов). " "Генерация ответа..."


# Синглтон для использования во всём приложении
rag_pipeline = RAGPipeline()
