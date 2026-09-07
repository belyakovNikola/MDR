"""
Настройка структурированного логирования через structlog.

Логи выводятся в формате JSON в продакшене
и в человекочитаемом формате в разработке.
"""

import logging
import sys
from typing import Any

import structlog

from app.core.config import get_settings

settings = get_settings()


def setup_logging() -> None:
    """
    Настраивает логирование для всего приложения.
    Вызывается один раз при старте приложения.
    """

    # Определяем формат вывода в зависимости от окружения
    # Используем Any, так как это разные типы рендереров
    renderer: Any
    if settings.DEBUG:
        renderer = structlog.dev.ConsoleRenderer(colors=True)
    else:
        renderer = structlog.processors.JSONRenderer()

    # Общие процессоры для всех логеров
    shared_processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.TimeStamper(fmt="iso"),
    ]

    # Настраиваем стандартный logging Python
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=logging.DEBUG if settings.DEBUG else logging.INFO,
    )

    # Настраиваем structlog
    structlog.configure(
        processors=[
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    # Применяем форматтер к стандартному логеру
    formatter = structlog.stdlib.ProcessorFormatter(
        processor=renderer,
        foreign_pre_chain=shared_processors,
    )

    # Устанавливаем форматтер на корневой логер
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)

    # Подавляем шумные логи библиотек
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    if not settings.DEBUG:
        logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """
    Возвращает логер с указанным именем.

    Использование:
        from app.core.logging import get_logger
        logger = get_logger(__name__)
        logger.info("Пользователь создан", user_id=123)
    """
    logger: structlog.stdlib.BoundLogger = structlog.get_logger(name)
    return logger
