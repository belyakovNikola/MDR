# Baby AI Backend - Удобные команды
# Использование: make <команда>

.PHONY: help install run run-prod test lint format type-check pre-commit docker-up docker-down docker-logs docker-ps docker-build migrate migrate-create migrate-down migrate-history seed clean health

# Цвета для вывода
GREEN  := \033[32m
YELLOW := \033[33m
RED    := \033[31m
NC     := \033[0m

help: ## Показать список доступных команд
	@echo "$(GREEN)Baby AI Backend — доступные команды:$(NC)"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(YELLOW)%-20s$(NC) %s\n", $$1, $$2}'

# ============================================
# Зависимости
# ============================================

install: ## Установить все зависимости и хуки
	poetry install
	poetry run pre-commit install
	@echo "$(GREEN)✓ Зависимости установлены$(NC)"

# ============================================
# Запуск сервера
# ============================================

run: ## Запустить сервер разработки (авто-перезагрузка)
	poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

run-prod: ## Запустить сервер в продакшен-режиме
	poetry run uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4

# ============================================
# Тесты и качество кода
# ============================================

test: ## Запустить тесты с покрытием
	poetry run pytest tests/ -v --cov=app --cov-report=term-missing

lint: ## Проверить код линтером
	poetry run ruff check app/ tests/ scripts/
	poetry run mypy app/

format: ## Отформатировать код
	poetry run ruff check --fix app/ tests/ scripts/
	poetry run ruff format app/ tests/ scripts/
	@echo "$(GREEN)✓ Код отформатирован$(NC)"

type-check: ## Проверить типы через mypy
	poetry run mypy app/

pre-commit: ## Запустить все pre-commit хуки
	poetry run pre-commit run --all-files

# ============================================
# Docker (Compose V2)
# ============================================

docker-up: ## Поднять все сервисы (Postgres, Redis, Qdrant)
	docker compose up -d
	@echo "$(GREEN)✓ Сервисы запущены. Ожидание готовности...$(NC)"
	@sleep 3
	@docker compose ps

docker-down: ## Остановить все сервисы
	docker compose down
	@echo "$(YELLOW)Сервисы остановлены$(NC)"

docker-restart: ## Перезапустить все сервисы
	docker compose down
	docker compose up -d

docker-logs: ## Показать логи всех контейнеров
	docker compose logs -f

docker-ps: ## Показать статус контейнеров
	docker compose ps

docker-build: ## Собрать Docker-образ приложения
	docker compose build api
	@echo "$(GREEN)✓ Образ собран$(NC)"

docker-prod: ## Запустить всё, включая приложение (продакшен)
	docker compose --profile prod up -d --build

# ============================================
# Миграции БД (Alembic)
# ============================================

migrate: ## Применить все миграции
	poetry run alembic upgrade head
	@echo "$(GREEN)✓ Миграции применены$(NC)"

migrate-down: ## Откатить последнюю миграцию
	poetry run alembic downgrade -1

migrate-create: ## Создать новую миграцию (пример: make migrate-create MSG="add avatar")
	poetry run alembic revision --autogenerate -m "$(MSG)"

migrate-history: ## Показать историю миграций
	poetry run alembic history

# ============================================
# Утилиты
# ============================================

seed: ## Загрузить базу знаний в Qdrant
	poetry run python scripts/seed_knowledge_base.py

health: ## Проверить здоровье всех сервисов
	@curl -s http://localhost:8000/health | python -m json.tool

clean: ## Очистить кэш и временные файлы
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .mypy_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .ruff_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@echo "$(GREEN)✓ Кэш очищен$(NC)"
