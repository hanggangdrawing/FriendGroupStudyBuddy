from pydantic import BaseModel, ConfigDict, Field


class QuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    category: str
    prompt: str
    choices: list[str]
    answer_index: int
    explanation: str


class AnswerIn(BaseModel):
    question_id: str
    correct: bool


class AttemptsIn(BaseModel):
    answers: list[AnswerIn] = Field(min_length=1, max_length=50)


class ProgressOut(BaseModel):
    category: str
    answered: int
    correct: int
    unlocked: int
    mastery_pct: int
