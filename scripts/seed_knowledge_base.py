"""
Скрипт загрузки базы знаний в Qdrant через YandexGPT embeddings.
Запуск: make seed
"""

import asyncio
import json
from pathlib import Path
from uuid import uuid4

from qdrant_client import AsyncQdrantClient
from qdrant_client.http import models as qdrant_models

from app.ai_engine.yandex_client import yandex_client
from app.core.config import get_settings
from app.core.logging import get_logger, setup_logging

setup_logging()
logger = get_logger(__name__)

settings = get_settings()

KNOWLEDGE_BASE_DIR = Path(__file__).parent.parent / "knowledge_base"

# YandexGPT лучше работает с более длинными чанками (до 2048 токенов)
CHUNK_SIZE = 800  # символов
CHUNK_OVERLAP = 100

# Размерность эмбеддингов YandexGPT (text-search-doc = 256).
# Вынесено в константу модуля, чтобы не зависеть от Settings.
EMBEDDING_DIMENSION = 256

# Размер батча для загрузки точек в Qdrant (уровень модуля = можно CAPS)
BATCH_SIZE = 50


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Разбивает текст на чанки с перекрытием."""
    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]

        if end < len(text):
            for sep in [". ", ".\n", "\n\n", "\n", " "]:
                last_sep = chunk.rfind(sep)
                if last_sep > chunk_size * 0.5:
                    chunk = chunk[: last_sep + len(sep)]
                    end = start + last_sep + len(sep)
                    break

        chunks.append(chunk.strip())
        start = end - overlap

    return [c for c in chunks if c]


async def load_articles() -> list[dict]:
    """Загружает все JSON-файлы из knowledge_base/."""
    articles = []
    for json_file in KNOWLEDGE_BASE_DIR.rglob("*.json"):
        try:
            with open(json_file, encoding="utf-8") as f:
                data = json.load(f)
                articles.append(data)
                logger.info("Загружен файл", file=json_file.name, title=data.get("title"))
        except Exception as e:
            logger.error("Ошибка чтения", file=str(json_file), error=str(e))
    return articles


async def main() -> None:
    """Основная функция загрузки."""
    logger.info("🚀 Начинаем загрузку базы знаний через YandexGPT")

    articles = await load_articles()
    if not articles:
        logger.error("Не найдено ни одного файла")
        return

    logger.info("Загружено статей", count=len(articles))

    qdrant_client = AsyncQdrantClient(url=settings.QDRANT_URL)
    collection_name = settings.QDRANT_COLLECTION

    # 1. Пробный эмбеддинг — узнаём РЕАЛЬНУЮ размерность у самого API
    probe_embedding = await yandex_client.get_embedding("пробный текст")
    dimension = len(probe_embedding)
    logger.info("Размерность эмбеддингов YandexGPT", dimension=dimension)

    # 2. Удаляем старую коллекцию (размерность могла измениться)
    collections = await qdrant_client.get_collections()
    if collection_name in [c.name for c in collections.collections]:
        logger.warning("Удаляем старую коллекцию", collection=collection_name)
        await qdrant_client.delete_collection(collection_name)

    # 3. Создаём коллекцию с реальной размерностью
    logger.info("Создаём коллекцию", collection=collection_name, dimension=dimension)
    await qdrant_client.create_collection(
        collection_name=collection_name,
        vectors_config=qdrant_models.VectorParams(
            size=dimension,
            distance=qdrant_models.Distance.COSINE,
        ),
    )

    all_points = []

    for article in articles:
        content = article.get("content", "")
        if not content:
            continue

        chunks = chunk_text(content, CHUNK_SIZE, CHUNK_OVERLAP)
        logger.info("Обработка статьи", title=article.get("title"), chunks=len(chunks))

        # Получаем эмбеддинги через YandexGPT
        try:
            embeddings = await yandex_client.get_embeddings_batch(chunks)
        except Exception as e:
            logger.error("Ошибка эмбеддингов", error=str(e), title=article.get("title"))
            continue

        # strict=True: гарантируем одинаковую длину списков (исправляет Ruff B905)
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings, strict=True)):
            point = qdrant_models.PointStruct(
                id=str(uuid4()),
                vector=embedding,
                payload={
                    "text": chunk,
                    "article_id": article.get("id"),
                    "title": article.get("title"),
                    "category": article.get("category"),
                    "age_range": article.get("age_range"),
                    "tags": article.get("tags", []),
                    "source": article.get("source"),
                    "chunk_index": i,
                    "total_chunks": len(chunks),
                },
            )
            all_points.append(point)

    # Загружаем батчами
    for i in range(0, len(all_points), BATCH_SIZE):
        batch = all_points[i : i + BATCH_SIZE]
        await qdrant_client.upsert(collection_name=collection_name, points=batch)
        logger.info(
            "Загружено точек",
            loaded=min(i + BATCH_SIZE, len(all_points)),
            total=len(all_points),
        )

    info = await qdrant_client.get_collection(collection_name)
    logger.info(
        "✅ Загрузка завершена",
        total_points=info.points_count,
        collection=collection_name,
    )

    await qdrant_client.close()


if __name__ == "__main__":
    asyncio.run(main())
