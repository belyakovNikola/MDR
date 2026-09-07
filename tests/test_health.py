import pytest


@pytest.mark.asyncio
async def test_healthcheck(client):
    """Проверяем, что healthcheck возвращает 200."""
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["version"] == "0.1.0"
