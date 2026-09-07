# 🍼 Baby AI Backend

AI-powered платформа для раннего развития детей (0-7 лет).

## 🚀 Быстрый старт

### Требования

- Python 3.11+
- Poetry 1.7+
- Docker Desktop (с Compose V2)
- Make

### Установка

```bash
# 1. Клонировать репозиторий
git clone <repo-url>
cd baby-ai-backend

# 2. Установить зависимости и хуки
make install

# 3. Скопировать переменные окружения
cp .env.example .env
# Отредактировать .env (добавить OPENAI_API_KEY и т.д.)

# 4. Поднять инфраструктуру (Postgres, Redis, Qdrant)
make docker-up

# 5. Применить миграции БД
make migrate

# 6. Запустить сервер
make run
```
