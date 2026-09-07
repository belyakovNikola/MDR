import pytest


@pytest.mark.asyncio
async def test_create_child(client, auth_headers):
    """Создание ребёнка."""
    response = await client.post(
        "/api/v1/children/",
        json={
            "name": "Алиса",
            "birth_date": "2024-01-15",
            "gender": "female",
            "notes": "Любит музыку",
        },
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Алиса"
    assert data["gender"] == "female"


@pytest.mark.asyncio
async def test_get_children_unauthorized(client):
    """Доступ к детям без авторизации должен вернуть 403."""
    response = await client.get("/api/v1/children/")
    assert response.status_code == 403
