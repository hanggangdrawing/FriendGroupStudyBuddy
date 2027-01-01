from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from backend.schemas.user import UserPublic


def _clean(value: str, label: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{label} is required")
    return cleaned


class PostCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=2000)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        return _clean(value, "Title")

    @field_validator("body")
    @classmethod
    def clean_body(cls, value: str) -> str:
        return _clean(value, "Body")


class ReactionIn(BaseModel):
    emoji: str = Field(min_length=1, max_length=16)

    @field_validator("emoji")
    @classmethod
    def clean_emoji(cls, value: str) -> str:
        return _clean(value, "Emoji")


class PostOut(BaseModel):
    id: int
    author: UserPublic
    title: str
    body: str
    reactions: dict[str, int]
    my_reactions: list[str]
    created_at: datetime | None = None
