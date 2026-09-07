# ============================================
# Baby AI Backend — Production Dockerfile
# Multi-stage build для минимального размера образа
# ============================================

# ============================================
# Этап 1: Установка зависимостей
# ============================================
FROM python:3.12-slim AS builder

# Устанавливаем Poetry
RUN pip install --no-cache-dir poetry==1.8.*

# Устанавливаем рабочую директорию
WORKDIR /app

# Копируем только файлы зависимостей для кэширования слоя
COPY pyproject.toml poetry.lock ./

# Экспортируем зависимости в requirements.txt (без dev-зависимостей)
RUN poetry export -f requirements.txt --without-hashes -o requirements.txt

# ============================================
# Этап 2: Финальный образ
# ============================================
FROM python:3.12-slim AS runtime

# Метаданные
LABEL maintainer="your@email.com"
LABEL description="Baby AI Backend - AI-powered child development platform"

# Устанавливаем переменные окружения
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Создаём не-привилегированного пользователя (безопасность)
RUN groupadd --gid 1000 appuser && \
    useradd --uid 1000 --gid appuser --shell /bin/bash --create-home appuser

WORKDIR /app

# Копируем зависимости из этапа сборки
COPY --from=builder /app/requirements.txt .

# Устанавливаем зависимости
RUN pip install --no-cache-dir -r requirements.txt

# Копируем код приложения
COPY --chown=appuser:appuser app ./app
COPY --chown=appuser:appuser alembic ./alembic
COPY --chown=appuser:appuser alembic.ini .

# Переключаемся на не-привилегированного пользователя
USER appuser

# Открываем порт
EXPOSE 8000

# Healthcheck для Docker
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# Команда запуска
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
