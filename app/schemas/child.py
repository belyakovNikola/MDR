from datetime import date, datetime

from pydantic import BaseModel, Field


class ChildCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    birth_date: date
    gender: str = "other"
    notes: str | None = None


class ChildUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    birth_date: date | None = None
    gender: str | None = None
    notes: str | None = None


class ChildResponse(BaseModel):
    id: int
    name: str
    birth_date: date
    gender: str
    notes: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
