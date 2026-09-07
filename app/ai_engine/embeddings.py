from openai import AsyncOpenAI

from app.core.config import get_settings

settings = get_settings()
client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)


async def get_embedding(text: str) -> list[float]:
    """
    Генерирует эмбеддинг для текста.

    Эмбеддинг — это векторное представление текста,
    которое позволяет искать семантически похожие тексты.
    """
    response = await client.embeddings.create(
        model=settings.EMBEDDING_MODEL,
        input=text,
    )
    return response.data[0].embedding


async def get_embeddings_batch(texts: list[str]) -> list[list[float]]:
    """
    Генерирует эмбеддинги для списка текстов (батч).
    Эффективнее, чем вызывать по одному.
    """
    response = await client.embeddings.create(
        model=settings.EMBEDDING_MODEL,
        input=texts,
    )
    return [item.embedding for item in response.data]
