from datetime import datetime

from pydantic import BaseModel, Field


class DiaryEntryCreate(BaseModel):
    child_id: int
    category: str = Field("note", max_length=50)
    title: str = Field(..., min_length=1, max_length=200)
    content: str | None = None


class DiaryEntryResponse(BaseModel):
    id: int
    child_id: int
    category: str
    title: str
    content: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
