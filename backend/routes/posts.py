from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.post import Post, PostReaction
from backend.models.user import User
from backend.schemas.posts import PostCreate, PostOut, ReactionIn
from backend.schemas.user import UserPublic
from backend.security import get_current_user

router = APIRouter()


def _post_out(post: Post, current_user: User) -> PostOut:
    counts: dict[str, int] = {}
    mine: list[str] = []
    for reaction in post.reactions:
        counts[reaction.emoji] = counts.get(reaction.emoji, 0) + 1
        if reaction.user_id == current_user.id:
            mine.append(reaction.emoji)
    return PostOut(
        id=post.id,
        author=UserPublic.model_validate(post.author),
        title=post.title,
        body=post.body,
        reactions=counts,
        my_reactions=mine,
        created_at=post.created_at,
    )


@router.get("", response_model=list[PostOut])
def list_posts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    posts = db.query(Post).order_by(Post.created_at.desc(), Post.id.desc()).all()
    return [_post_out(post, current_user) for post in posts]


@router.post("", response_model=PostOut, status_code=201)
def create_post(
    payload: PostCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    post = Post(author_id=current_user.id, title=payload.title, body=payload.body)
    db.add(post)
    db.commit()
    db.refresh(post)
    return _post_out(post, current_user)


@router.post("/{post_id}/react", response_model=PostOut)
def react_post(
    post_id: int,
    payload: ReactionIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    post = db.get(Post, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    existing = (
        db.query(PostReaction)
        .filter(
            PostReaction.post_id == post_id,
            PostReaction.user_id == current_user.id,
            PostReaction.emoji == payload.emoji,
        )
        .first()
    )
    if existing:
        db.delete(existing)
    else:
        db.add(PostReaction(post_id=post_id, user_id=current_user.id, emoji=payload.emoji))
    db.commit()
    db.refresh(post)
    return _post_out(post, current_user)
