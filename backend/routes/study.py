from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import Integer, cast, distinct, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.attempt import QuizAnswer
from backend.models.question import Question
from backend.models.user import User
from backend.schemas.study import (
    AskIn,
    AskOut,
    AnswerIn,
    AnswerOut,
    CardsIn,
    CardsOut,
    ProgressOut,
    QuestionOut,
)
from backend.security import get_current_user, get_optional_user
from backend.services import ai

router = APIRouter()


@router.get("/questions", response_model=list[QuestionOut])
def list_questions(
    category: str,
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    return (
        db.query(Question)
        .filter(Question.category == category)
        .order_by(func.random())
        .limit(limit)
        .all()
    )


@router.post("/answer", response_model=AnswerOut)
def answer(
    payload: AnswerIn,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Grade one answer on the server.

    Policy (issue #39): only a signed-in user's first answer to a question counts
    toward progress. Retakes are still graded so the quiz shows feedback, but they
    are not saved and the response says why.
    """
    question = db.get(Question, payload.question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Question not found")
    if payload.choice_index >= len(question.choices):
        raise HTTPException(status_code=422, detail="choice_index is out of range")

    correct = payload.choice_index == question.answer_index
    reason = None
    if current_user is None:
        reason = "offline"
    elif _already_answered(db, current_user.id, question.id):
        reason = "already_answered"
    else:
        db.add(QuizAnswer(user_id=current_user.id, question_id=question.id, correct=correct))
        try:
            db.commit()
        except IntegrityError:
            # Two requests for the same question at once (e.g. a double tap):
            # the unique constraint kept the first one.
            db.rollback()
            reason = "already_answered"

    return AnswerOut(
        correct=correct,
        answer_index=question.answer_index,
        explanation=question.explanation,
        recorded=reason is None,
        not_recorded_reason=reason,
    )


def _already_answered(db: Session, user_id: str, question_id: str) -> bool:
    return (
        db.query(QuizAnswer.id)
        .filter(QuizAnswer.user_id == user_id, QuizAnswer.question_id == question_id)
        .first()
        is not None
    )


@router.get("/progress", response_model=list[ProgressOut])
def get_progress(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(
            Question.category,
            func.count(QuizAnswer.id),
            func.sum(cast(QuizAnswer.correct, Integer)),
            func.count(distinct(QuizAnswer.question_id)),
        )
        .join(Question, Question.id == QuizAnswer.question_id)
        .filter(QuizAnswer.user_id == current_user.id)
        .group_by(Question.category)
        .all()
    )
    return [
        ProgressOut(
            category=category,
            answered=answered,
            correct=correct or 0,
            unlocked=unlocked,
            mastery_pct=round((correct or 0) / answered * 100),
        )
        for category, answered, correct, unlocked in rows
    ]


@router.post("/ai/cards", response_model=CardsOut)
def ai_cards(payload: CardsIn, current_user: User = Depends(get_current_user)):
    try:
        cards, mode = ai.generate_cards(payload.text, payload.count)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return CardsOut(cards=cards, mode=mode)


@router.post("/ai/ask", response_model=AskOut)
def ai_ask(payload: AskIn, current_user: User = Depends(get_current_user)):
    answer, mode = ai.answer_question(payload.question, payload.context)
    return AskOut(answer=answer, mode=mode)