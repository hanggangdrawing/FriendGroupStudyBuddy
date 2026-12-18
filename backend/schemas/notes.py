from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from backend.schemas.user import UserPublic


def _clean(value: str, label: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{label} is required")
    return cleaned


class NoteCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=20000)
    pinned: bool = False

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        return _clean(value, "Title")

    @field_validator("body")
    @classmethod
    def clean_body(cls, value: str) -> str:
        return _clean(value, "Body")


class NoteUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    body: str | None = Field(default=None, min_length=1, max_length=20000)
    pinned: bool | None = None

    @field_validator("title", "body")
    @classmethod
    def clean_optional(cls, value: str | None) -> str | None:
        return None if value is None else _clean(value, "Field")


class NoteOut(BaseModel):
    id: int
    title: str
    body: str
    pinned: bool
    author: UserPublic
    created_at: datetime | None = None
    updated_at: datetime | None = None
