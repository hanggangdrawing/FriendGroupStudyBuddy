from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from backend.schemas.user import UserPublic

TaskStatus = Literal["todo", "doing", "done"]


def _clean_title(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Title is required")
    return cleaned


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    status: TaskStatus = "todo"
    assignee: str | None = None  # user id; defaults to the creator

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        return _clean_title(value)


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    status: TaskStatus | None = None
    assignee: str | None = None  # user id, or null to unassign

    @field_validator("title")
    @classmethod
    def clean_optional_title(cls, value: str | None) -> str | None:
        return None if value is None else _clean_title(value)


class TaskOut(BaseModel):
    id: int
    title: str
    status: TaskStatus
    author: UserPublic
    assignee: UserPublic | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
