from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.chat import ChatMessage
from backend.models.user import User
from backend.schemas.chat import ChatMessageCreate, ChatMessageOut
from backend.schemas.user import UserPublic
from backend.security import get_current_user

router = APIRouter()


def _message_out(message: ChatMessage) -> ChatMessageOut:
    return ChatMessageOut(
        id=message.id,
        text=message.text,
        author=UserPublic.model_validate(message.author),
        created_at=message.created_at,
    )


@router.get("/messages", response_model=list[ChatMessageOut])
def list_messages(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    messages = db.query(ChatMessage).order_by(ChatMessage.id).all()
    return [_message_out(message) for message in messages]


@router.post("/messages", response_model=ChatMessageOut, status_code=201)
def send_message(
    payload: ChatMessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    message = ChatMessage(author_id=current_user.id, text=payload.text)
    db.add(message)
    db.commit()
    db.refresh(message)
    return _message_out(message)
