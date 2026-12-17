from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from backend.schemas.user import UserPublic


class ChatMessageCreate(BaseModel):
    text: str = Field(min_length=1, max_length=2000)

    @field_validator("text")
    @classmethod
    def clean_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message can't be blank")
        return cleaned


class ChatMessageOut(BaseModel):
    id: int
    text: str
    author: UserPublic
    created_at: datetime | None = None
