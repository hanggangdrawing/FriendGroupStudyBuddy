from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from backend.schemas.user import UserPublic

# Same palette as the seed decks, so new decks fit the Study screen.
DECK_COLORS = ["#6E7B4F", "#B8553A", "#C9924A", "#8A3E58"]


def _required(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("This field is required")
    return cleaned


class CardIn(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    answer: str = Field(min_length=1, max_length=1000)

    @field_validator("question", "answer")
    @classmethod
    def clean(cls, value: str) -> str:
        return _required(value)


class DeckCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    subtitle: str = Field(default="", max_length=200)
    color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")  # None = pick one
    cards: list[CardIn] = Field(default_factory=list, max_length=100)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        return _required(value)

    @field_validator("subtitle")
    @classmethod
    def clean_subtitle(cls, value: str) -> str:
        return value.strip()


class CardOut(BaseModel):
    id: int
    question: str
    answer: str
    known: bool | None = None  # this user's mark; None = not studied yet


class DeckSummary(BaseModel):
    id: int
    title: str
    subtitle: str
    color: str
    owner: UserPublic
    card_count: int
    known_count: int  # cards this user marked known
    created_at: datetime | None = None


class DeckDetail(DeckSummary):
    cards: list[CardOut]


class ProgressIn(BaseModel):
    known: bool


class ProgressOut(BaseModel):
    card_id: int
    known: bool