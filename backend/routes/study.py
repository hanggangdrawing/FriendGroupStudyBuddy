from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import Integer, cast, distinct, func
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.attempt import QuizAnswer
from backend.models.question import Question
from backend.models.user import User
from backend.schemas.study import AttemptsIn, ProgressOut, QuestionOut
from backend.security import get_current_user

router = APIRouter()


@router.get("/questions", response_model=list[QuestionOut])
def list_questions(
    category: str,
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    # shortcut: answer_index is sent to the client and scoring happens there; move
    # grading to the server if scores ever need to be trustworthy.
    return (
        db.query(Question)
        .filter(Question.category == category)
        .order_by(func.random())
        .limit(limit)
        .all()
    )


@router.post("/attempts", status_code=201)
def save_attempts(
    payload: AttemptsIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ids = {answer.question_id for answer in payload.answers}
    known = {row[0] for row in db.query(Question.id).filter(Question.id.in_(ids)).all()}
    unknown = ids - known
    if unknown:
        raise HTTPException(status_code=400, detail=f"Unknown question ids: {sorted(unknown)}")

    db.add_all([
        QuizAnswer(user_id=current_user.id, question_id=answer.question_id, correct=answer.correct)
        for answer in payload.answers
    ])
    db.commit()
    return {"saved": len(payload.answers)}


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
