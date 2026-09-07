from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import UnauthorizedException, ValidationException
from app.core.security import create_access_token, hash_password, verify_password
from app.db.repositories.user_repo import UserRepository
from app.models.user import User
from app.schemas.user import TokenResponse, UserCreate, UserLogin, UserResponse


class AuthService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.user_repo = UserRepository(session)

    async def register(self, data: UserCreate) -> UserResponse:
        if await self.user_repo.email_exists(data.email):
            raise ValidationException(detail=f"Пользователь с email {data.email} уже существует")

        user = User(
            email=data.email, hashed_password=hash_password(data.password), full_name=data.full_name
        )

        user = await self.user_repo.create(user)
        await self.session.commit()

        return UserResponse.model_validate(user)

    async def login(self, data: UserLogin) -> TokenResponse:
        user = await self.user_repo.get_by_email(data.email)

        if user is None or not verify_password(data.password, user.hashed_password):
            raise UnauthorizedException(detail="Неверный email или пароль")

        token = create_access_token(subject=user.id)

        return TokenResponse(access_token=token)
