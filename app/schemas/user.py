from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr = Field(..., max_length=128)
    password: str = Field(..., min_length=8, max_length=64)
    full_name: str | None = Field(None, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserUpdate(BaseModel):
    full_name: str | None = Field(None, max_length=128)
    is_premium: bool | None = None


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str | None
    is_verified: bool
    is_premium: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
