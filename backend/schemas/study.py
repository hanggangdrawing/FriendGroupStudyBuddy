from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class QuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    category: str
    prompt: str
    choices: list[str]
    # answer_index and explanation are left out on purpose: the server grades
    # each answer through POST /study/answer and only then reveals them.


class AnswerIn(BaseModel):
    question_id: str
    choice_index: int = Field(ge=0)


class AnswerOut(BaseModel):
    correct: bool
    answer_index: int
    explanation: str
    # True only when this answer was saved and counts toward /study/progress.
    recorded: bool
    # Why it didn't count: "offline" (no token) or "already_answered" (only the
    # first answer to a question counts). None when recorded is True.
    not_recorded_reason: Literal["offline", "already_answered"] | None = None


class ProgressOut(BaseModel):
    category: str
    answered: int
    correct: int
    unlocked: int
    mastery_pct: int


class CardsIn(BaseModel):
    text: str = Field(min_length=3, max_length=8000)
    count: int = Field(default=5, ge=3, le=10)


class Card(BaseModel):
    q: str
    a: str


class CardsOut(BaseModel):
    cards: list[Card]
    mode: str  # "ai" or "local"


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    context: str = Field(default="", max_length=8000)


class AskOut(BaseModel):
    answer: str
    mode: str