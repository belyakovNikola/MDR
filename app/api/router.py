from fastapi import APIRouter

from app.api.v1.endpoints import ai_chat, auth, children, diary

api_router = APIRouter()

# Подключаем роутеры с префиксом /api/v1
api_router.include_router(auth.router)
api_router.include_router(children.router)
api_router.include_router(diary.router)
api_router.include_router(ai_chat.router)
