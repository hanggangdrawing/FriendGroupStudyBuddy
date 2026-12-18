from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from backend.schemas.user import UserPublic


class PollCreate(BaseModel):
    question: str = Field(min_length=1, max_length=200)
    options: list[str] = Field(min_length=2, max_length=10)

    @field_validator("question")
    @classmethod
    def clean_question(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Question is required")
        return cleaned

    @field_validator("options")
    @classmethod
    def clean_options(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values]
        if any(not value for value in cleaned):
            raise ValueError("Options can't be blank")
        if any(len(value) > 100 for value in cleaned):
            raise ValueError("Options must be 100 characters or fewer")
        if len({value.casefold() for value in cleaned}) != len(cleaned):
            raise ValueError("Options must be unique")
        return cleaned


class VoteIn(BaseModel):
    option_id: int


class PollOptionOut(BaseModel):
    id: int
    label: str
    votes: list[UserPublic]


class PollOut(BaseModel):
    id: int
    question: str
    author: UserPublic
    created_at: datetime | None = None
    options: list[PollOptionOut]
