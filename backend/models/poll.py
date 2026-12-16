from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import relationship

from backend.database import Base


class Poll(Base):
    __tablename__ = "polls"

    id = Column(Integer, primary_key=True, autoincrement=True)
    author_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    question = Column(String, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    author = relationship("User")
    options = relationship(
        "PollOption",
        back_populates="poll",
        cascade="all, delete-orphan",
        order_by="PollOption.id",
    )


class PollOption(Base):
    __tablename__ = "poll_options"

    id = Column(Integer, primary_key=True, autoincrement=True)
    poll_id = Column(Integer, ForeignKey("polls.id"), nullable=False, index=True)
    label = Column(String, nullable=False)

    poll = relationship("Poll", back_populates="options")
    votes = relationship(
        "PollVote",
        back_populates="option",
        cascade="all, delete-orphan",
        order_by="PollVote.id",
    )


class PollVote(Base):
    __tablename__ = "poll_votes"
    __table_args__ = (UniqueConstraint("poll_id", "user_id", name="uq_poll_votes_poll_user"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    poll_id = Column(Integer, ForeignKey("polls.id"), nullable=False, index=True)
    option_id = Column(Integer, ForeignKey("poll_options.id"), nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)

    option = relationship("PollOption", back_populates="votes")
    user = relationship("User")
