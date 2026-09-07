"""
Тесты для AI-чата и guardrails.
"""

import pytest

from app.ai_engine.guardrails import anonymize_query, check_red_flags, check_response_safety


def test_red_flags_detection():
    assert check_red_flags("У ребёнка температура выше 38") is True
    assert check_red_flags("Судороги начались") is True
    assert check_red_flags("Не дышит, что делать?") is True
    assert check_red_flags("Когда начнёт ползать?") is False
    assert check_red_flags("Как укладывать спать?") is False


def test_response_safety():
    assert check_response_safety("У вашего ребенка аутизм") is False
    assert check_response_safety("Назначаем антибиотики") is False
    assert check_response_safety("Рекомендую обратиться к педиатру") is True


def test_anonymize_query():
    result = anonymize_query("Моего Миша 2 годика")
    assert "Миша" not in result or "ребёнок" in result


@pytest.mark.asyncio
async def test_ask_ai_unauthorized(client):
    response = await client.post(
        "/api/v1/ai/ask",
        json={"question": "Как укладывать спать?"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_chat_history(client, auth_headers):
    response = await client.get("/api/v1/ai/history", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_ask_ai_red_flag(client, auth_headers):
    """Запрос с красным флагом."""
    # Включаем mock-режим для теста
    from app.core.config import get_settings

    settings = get_settings()
    original = settings.USE_MOCK_AI
    settings.USE_MOCK_AI = True

    try:
        response = await client.post(
            "/api/v1/ai/ask",
            json={"question": "У ребёнка температура 39, что делать?"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["is_red_flag"] is True
    finally:
        settings.USE_MOCK_AI = original
