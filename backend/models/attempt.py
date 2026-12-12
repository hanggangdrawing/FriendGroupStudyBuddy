from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, func

from backend.database import Base


class QuizAnswer(Base):
    __tablename__ = "quiz_answers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    question_id = Column(String, ForeignKey("questions.id"), nullable=False, index=True)
    # shortcut: the client reports whether the answer was right; grade on the
    # server if progress ever needs to be trustworthy (leaderboards, rewards).
    correct = Column(Boolean, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
