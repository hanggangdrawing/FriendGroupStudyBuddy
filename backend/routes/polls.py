from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.poll import Poll, PollOption, PollVote
from backend.models.user import User
from backend.schemas.poll import PollCreate, PollOptionOut, PollOut, VoteIn
from backend.schemas.user import UserPublic
from backend.security import get_current_user

router = APIRouter()


def _poll_out(poll: Poll) -> PollOut:
    return PollOut(
        id=poll.id,
        question=poll.question,
        author=UserPublic.model_validate(poll.author),
        created_at=poll.created_at,
        options=[
            PollOptionOut(
                id=option.id,
                label=option.label,
                votes=[UserPublic.model_validate(vote.user) for vote in option.votes],
            )
            for option in poll.options
        ],
    )


@router.get("", response_model=list[PollOut])
def list_polls(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    polls = db.query(Poll).order_by(Poll.created_at.desc(), Poll.id.desc()).all()
    return [_poll_out(poll) for poll in polls]


@router.post("", response_model=PollOut, status_code=201)
def create_poll(
    payload: PollCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    poll = Poll(author_id=current_user.id, question=payload.question)
    poll.options = [PollOption(label=label) for label in payload.options]
    db.add(poll)
    db.commit()
    db.refresh(poll)
    return _poll_out(poll)


@router.post("/{poll_id}/vote", response_model=PollOut)
def vote_poll(
    poll_id: int,
    payload: VoteIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    poll = db.get(Poll, poll_id)
    if not poll:
        raise HTTPException(status_code=404, detail="Poll not found")

    option = db.get(PollOption, payload.option_id)
    if not option or option.poll_id != poll_id:
        raise HTTPException(status_code=400, detail="Option does not belong to this poll")

    vote = (
        db.query(PollVote)
        .filter(PollVote.poll_id == poll_id, PollVote.user_id == current_user.id)
        .first()
    )
    if vote:
        vote.option_id = option.id
    else:
        db.add(PollVote(poll_id=poll_id, option_id=option.id, user_id=current_user.id))
    db.commit()
    db.refresh(poll)
    return _poll_out(poll)
