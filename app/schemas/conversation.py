from pydantic import BaseModel, Field
import uuid

from app.schemas.openai.response.moderation import ModerationCategoryScores


class Message(BaseModel):
    message_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    role_idx: int = Field(default=None)
    content: str


class ModeratedMessage(Message):
    category_scores: ModerationCategoryScores


class Conversation(BaseModel):
    conversation_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    character_name: str
    messages: list[Message | ModeratedMessage]
