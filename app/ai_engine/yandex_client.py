"""
Клиент для работы с YandexGPT через REST API.
Используем httpx напрямую для стабильности.

Endpoints (актуальные на 2026 год):
- Embeddings: https://llm.api.cloud.yandex.net/foundationModels/v1/textEmbedding
- Completions: https://llm.api.cloud.yandex.net/foundationModels/v1/completion

ВАЖНО:
- Для эмбеддингов префикс URI: emb://<folder_id>/<model>/latest
- Для генерации префикс URI: gpt://<folder_id>/<model>/latest
"""

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)

YANDEX_EMBEDDINGS_URL = "https://llm.api.cloud.yandex.net/foundationModels/v1/textEmbedding"
YANDEX_COMPLETIONS_URL = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"


class YandexGPTClient:
    """Клиент для работы с YandexGPT API."""

    def __init__(self) -> None:
        self.api_key = settings.YANDEX_API_KEY
        self.folder_id = settings.YANDEX_FOLDER_ID
        self.embedding_model = settings.YANDEX_EMBEDDING_MODEL
        self.completion_model = settings.YANDEX_COMPLETION_MODEL

        if not self.api_key or not self.folder_id:
            logger.warning("YandexGPT API key или folder_id не настроены")

        self.headers = {
            "Authorization": f"Api-Key {self.api_key}",
            "Content-Type": "application/json",
        }

        # ⚠️ КЛЮЧЕВОЕ ИСПРАВЛЕНИЕ: разные префиксы для embeddings и completions
        # emb:// для эмбеддингов (text-search-doc / text-search-query)
        # gpt:// для генерации (yandexgpt / yandexgpt-lite)
        self.embedding_uri = f"emb://{self.folder_id}/{self.embedding_model}/latest"
        self.completion_uri = f"gpt://{self.folder_id}/{self.completion_model}/latest"

        logger.info(
            "YandexGPT клиент инициализирован",
            embedding_uri=self.embedding_uri,
            completion_uri=self.completion_uri,
        )

    async def get_embedding(self, text: str) -> list[float]:
        """
        Генерирует эмбеддинг для одного текста.
        YandexGPT text-search-doc возвращает вектор размерностью 256.
        """
        if not text.strip():
            raise ValueError("Пустой текст для эмбеддинга")

        payload = {
            "modelUri": self.embedding_uri,
            "text": text,
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                YANDEX_EMBEDDINGS_URL,
                headers=self.headers,
                json=payload,
            )

            if response.status_code != 200:
                logger.error(
                    "Ошибка YandexGPT embeddings",
                    status=response.status_code,
                    body=response.text[:500],
                    model_uri=self.embedding_uri,
                )
                response.raise_for_status()

            data = response.json()

        embedding: list[float] = data.get("embedding", [])
        if not embedding:
            raise ValueError("Пустой эмбеддинг от YandexGPT")

        return embedding

    async def get_embeddings_batch(self, texts: list[str]) -> list[list[float]]:
        """
        Генерирует эмбеддинги для списка текстов.
        YandexGPT не поддерживает батчинг — делаем по одному.
        """
        embeddings = []
        for i, text in enumerate(texts):
            try:
                emb = await self.get_embedding(text)
                embeddings.append(emb)
                if (i + 1) % 5 == 0:
                    logger.info("Эмбеддинги", progress=f"{i + 1}/{len(texts)}")
            except Exception as e:
                logger.error(
                    "Ошибка получения эмбеддинга",
                    error=str(e),
                    text_preview=text[:80],
                    index=i,
                )
                raise
        return embeddings

    async def generate_completion(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 800,
    ) -> tuple[str, int]:
        """
        Генерирует ответ через YandexGPT.

        Args:
            messages: [{"role": "system|user|assistant", "content": "..."}]
            temperature: 0.0 - 1.0
            max_tokens: максимальное количество токенов в ответе

        Returns:
            (answer_text, total_tokens)
        """
        # YandexGPT использует "text" вместо "content"
        yandex_messages = [{"role": m["role"], "text": m["content"]} for m in messages]

        payload = {
            "modelUri": self.completion_uri,
            "completionOptions": {
                "stream": False,
                "temperature": temperature,
                "maxTokens": str(max_tokens),
            },
            "messages": yandex_messages,
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                YANDEX_COMPLETIONS_URL,
                headers=self.headers,
                json=payload,
            )

            if response.status_code != 200:
                logger.error(
                    "Ошибка YandexGPT completions",
                    status=response.status_code,
                    body=response.text[:500],
                    model_uri=self.completion_uri,
                )
                response.raise_for_status()

            data = response.json()

        # Извлекаем ответ и количество токенов
        alternatives = data.get("result", {}).get("alternatives", [])
        if not alternatives:
            raise ValueError("Пустой ответ от YandexGPT")

        answer: str = alternatives[0].get("message", {}).get("text", "")
        usage = data.get("usage", {})
        total_tokens: int = int(usage.get("totalTokens", 0))

        return answer, total_tokens


# Синглтон
yandex_client = YandexGPTClient()
