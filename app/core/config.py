from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEV_SECRET_KEY = "dev-only-insecure-key-change-in-production"


class Settings(BaseSettings):
    """Централизованная конфигурация приложения."""

    # Приложение
    PROJECT_NAME: str = "Baby AI Backend"
    DEBUG: bool = False
    SECRET_KEY: str = _DEV_SECRET_KEY
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080

    # База данных
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "baby_app"
    POSTGRES_PASSWORD: str = "secret123"
    POSTGRES_DB: str = "baby_ai"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Qdrant (векторная БД)
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_COLLECTION: str = "knowledge_base"

    # YandexGPT (основной провайдер)
    YANDEX_API_KEY: str = ""
    YANDEX_FOLDER_ID: str = ""
    YANDEX_EMBEDDING_MODEL: str = "text-search-doc"
    YANDEX_COMPLETION_MODEL: str = "yandexgpt"

    # OpenAI (для совместимости, не используется)
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = ""
    EMBEDDING_MODEL: str = ""

    # Mock-режим
    USE_MOCK_AI: bool = False

    # CORS
    ALLOWED_ORIGINS: list[str] = ["http://localhost:3000"]

    # Лимиты
    FREE_TIER_DAILY_LIMIT: int = 20
    PREMIUM_TIER_DAILY_LIMIT: int = 200

    @property
    def postgres_url(self) -> str:
        """URL подключения к PostgreSQL для async-драйвера."""
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def embedding_dimension(self) -> int:
        """Размерность эмбеддингов YandexGPT (text-search-doc = 256)."""
        return 256

    @model_validator(mode="after")
    def _ensure_secret_key_in_production(self) -> "Settings":
        """Запрещает запуск в продакшене с дефолтным SECRET_KEY."""
        if not self.DEBUG and self.SECRET_KEY == _DEV_SECRET_KEY:
            raise ValueError("SECRET_KEY must be set via .env in production (DEBUG=False)")
        return self

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )


@lru_cache
def get_settings() -> Settings:
    """Возвращает настройки (кэшируются при первом вызове)."""
    return Settings()
