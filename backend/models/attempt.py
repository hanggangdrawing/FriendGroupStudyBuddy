from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, func

from backend.database import Base


class QuizAnswer(Base):
    __tablename__ = "quiz_answers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    question_id = Column(String, ForeignKey("questions.id"), nullable=False, index=True)
    # Set by the server in POST /study/answer, never reported by the client.
    correct = Column(Boolean, nullable=False)
    created_at = Column(DateTime, server_default=func.now())