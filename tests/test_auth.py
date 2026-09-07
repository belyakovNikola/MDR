import pytest


@pytest.mark.asyncio
async def test_register_success(client):
    """Успешная регистрация."""
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "newuser@example.com",
            "password": "SecurePass123!",
            "full_name": "New Parent",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "newuser@example.com"
    assert data["full_name"] == "New Parent"
    assert "id" in data


@pytest.mark.asyncio
async def test_login_wrong_password(client):
    """Вход с неверным паролем для несуществующего пользователя."""
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "nonexistent@example.com",
            "password": "WrongPassword!",
        },
    )
    assert response.status_code == 401
