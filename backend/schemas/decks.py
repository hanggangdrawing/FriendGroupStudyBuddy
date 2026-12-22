from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from backend.schemas.user import UserPublic


def _clean_required(value: str, label: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{label} is required")
    return cleaned


class CardCreate(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    answer: str = Field(min_length=1, max_length=4000)

    @field_validator("question")
    @classmethod
    def clean_question(cls, value: str) -> str:
        return _clean_required(value, "Question")

    @field_validator("answer")
    @classmethod
    def clean_answer(cls, value: str) -> str:
        return _clean_required(value, "Answer")


class DeckCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    subtitle: str = Field(default="", max_length=300)
    color: str = Field(default="#6E7B4F", pattern=r"^#[0-9A-Fa-f]{6}$")
    cards: list[CardCreate] = Field(default_factory=list, max_length=100)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        return _clean_required(value, "Title")

    @field_validator("subtitle")
    @classmethod
    def clean_subtitle(cls, value: str) -> str:
        return value.strip()


class CardOut(BaseModel):
    id: int
    question: str
    answer: str
    known: bool = False


class DeckOut(BaseModel):
    id: int
    title: str
    subtitle: str
    color: str
    owner: UserPublic
    cards: list[CardOut]
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ProgressIn(BaseModel):
    known: bool


class ProgressOut(BaseModel):
    card_id: int
    known: bool
