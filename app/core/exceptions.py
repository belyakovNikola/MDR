from fastapi import HTTPException, status


class AppException(HTTPException):
    """Базовый класс для всех исключений приложения."""

    def __init__(self, status_code: int, detail: str, error_code: str | None = None):
        self.error_code = error_code
        super().__init__(status_code=status_code, detail=detail)


class NotFoundException(AppException):
    """Ресурс не найден (404)."""

    def __init__(self, detail: str = "Ресурс не найден"):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=detail,
            error_code="NOT_FOUND",
        )


class UnauthorizedException(AppException):
    """Не авторизован (401)."""

    def __init__(self, detail: str = "Требуется авторизация"):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            error_code="UNAUTHORIZED",
        )


class ForbiddenException(AppException):
    """Доступ запрещён (403)."""

    def __init__(self, detail: str = "Доступ запрещён"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail,
            error_code="FORBIDDEN",
        )


class ValidationException(AppException):
    """Ошибка валидации (422)."""

    def __init__(self, detail: str = "Ошибка валидации данных"):
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=detail,
            error_code="VALIDATION_ERROR",
        )


class RateLimitException(AppException):
    """Превышен лимит запросов (429)."""

    def __init__(self, detail: str = "Превышен дневной лимит запросов"):
        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=detail,
            error_code="RATE_LIMIT_EXCEEDED",
        )


class AIServiceException(AppException):
    """Ошибка при работе с AI-сервисом (503)."""

    def __init__(self, detail: str = "AI-сервис временно недоступен"):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
            error_code="AI_SERVICE_ERROR",
        )
