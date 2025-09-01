from enum import Enum

from pydantic import BaseModel


class ModerationCategories(Enum):
    SEXUAL = "sexual"
    HATE = "hate"
    HARASSMENT = "harassment"
    SELF_HARM = "self-harm"
    VIOLENCE = "violence"


class ModerationRequest(BaseModel):
    message_id: str
    content: str
    categories: list[str]
