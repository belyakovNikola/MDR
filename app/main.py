from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Any

import redis.asyncio as aioredis
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from qdrant_client import AsyncQdrantClient
from sqlalchemy import text

from app.api.router import api_router
from app.core.config import get_settings
from app.core.logging import get_logger, setup_logging
from app.db.session import AsyncSessionLocal

settings = get_settings()

# Инициализируем логирование
setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Жизненный цикл приложения.
    Код до `yield` выполняется при старте, после — при остановке.
    """
    logger.info(
        "Сервер запускается",
        project=settings.PROJECT_NAME,
        debug=settings.DEBUG,
        version="0.1.0",
    )

    # TODO (Шаг 5): Инициализация Qdrant коллекции для базы знаний

    yield

    logger.info("Сервер останавливается")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version="0.1.0",
    description="AI-powered платформа для раннего развития детей",
    lifespan=lifespan,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключаем роуты
app.include_router(api_router, prefix="/api/v1")


@app.middleware("http")
async def log_requests(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """
    Middleware для логирования всех запросов.
    """
    response = await call_next(request)

    logger.info(
        "HTTP запрос",
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
    )

    return response


@app.get("/health", tags=["Система"])
async def healthcheck() -> dict[str, Any]:
    """
    Проверка работоспособности сервиса и всех зависимостей.
    Возвращает статус каждого компонента.
    """
    health_status: dict[str, Any] = {
        "status": "healthy",
        "version": "0.1.0",
        "project": settings.PROJECT_NAME,
        "services": {},
    }

    all_healthy = True

    # 1. Проверка PostgreSQL
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        health_status["services"]["postgres"] = "healthy"
    except Exception as e:
        health_status["services"]["postgres"] = f"unhealthy: {e!s}"
        all_healthy = False
        logger.error("Ошибка подключения к PostgreSQL", error=str(e))

    # 2. Проверка Redis
    try:
        r = aioredis.from_url(settings.REDIS_URL)
        await r.ping()
        await r.aclose()
        health_status["services"]["redis"] = "healthy"
    except Exception as e:
        health_status["services"]["redis"] = f"unhealthy: {e!s}"
        all_healthy = False
        logger.error("Ошибка подключения к Redis", error=str(e))

    # 3. Проверка Qdrant
    try:
        qdrant = AsyncQdrantClient(url=settings.QDRANT_URL)
        await qdrant.get_collections()
        await qdrant.close()
        health_status["services"]["qdrant"] = "healthy"
    except Exception as e:
        health_status["services"]["qdrant"] = f"unhealthy: {e!s}"
        all_healthy = False
        logger.error("Ошибка подключения к Qdrant", error=str(e))

    # Обновляем общий статус
    health_status["status"] = "healthy" if all_healthy else "degraded"

    return health_status
