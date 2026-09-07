from pydantic import BaseModel, Field


class AIChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    child_id: int | None = None  # Если вопрос про конкретного ребёнка


class AIChatResponse(BaseModel):
    answer: str
    sources: list[str] = []  # Источники, на которые опирался ИИ
    is_red_flag: bool = False  # Был ли обнаружен "красный флаг"
