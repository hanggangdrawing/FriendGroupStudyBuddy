from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.deck import Card, CardProgress, Deck
from backend.models.user import User
from backend.schemas.decks import CardCreate, CardOut, DeckCreate, DeckOut, ProgressIn, ProgressOut
from backend.schemas.user import UserPublic
from backend.security import get_current_user

router = APIRouter()


def _progress_map(db: Session, user_id: str) -> dict[int, bool]:
    rows = db.query(CardProgress).filter(CardProgress.user_id == user_id).all()
    return {row.card_id: row.known for row in rows}


def _deck_out(deck: Deck, progress: dict[int, bool]) -> DeckOut:
    return DeckOut(
        id=deck.id,
        title=deck.title,
        subtitle=deck.subtitle,
        color=deck.color,
        owner=UserPublic.model_validate(deck.owner),
        cards=[
            CardOut(
                id=card.id,
                question=card.question,
                answer=card.answer,
                known=progress.get(card.id, False),
            )
            for card in deck.cards
        ],
        created_at=deck.created_at,
        updated_at=deck.updated_at,
    )


def _find_progress(db: Session, user_id: str, card_id: int) -> CardProgress | None:
    return (
        db.query(CardProgress)
        .filter(CardProgress.user_id == user_id, CardProgress.card_id == card_id)
        .first()
    )


def _get_deck_or_404(db: Session, deck_id: int) -> Deck:
    deck = db.get(Deck, deck_id)
    if not deck:
        raise HTTPException(status_code=404, detail="Deck not found")
    return deck


@router.get("", response_model=list[DeckOut])
def list_decks(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    decks = db.query(Deck).order_by(Deck.created_at.desc(), Deck.id.desc()).all()
    progress = _progress_map(db, current_user.id)
    return [_deck_out(deck, progress) for deck in decks]


@router.get("/{deck_id}", response_model=DeckOut)
def get_deck(
    deck_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    deck = _get_deck_or_404(db, deck_id)
    return _deck_out(deck, _progress_map(db, current_user.id))


@router.post("", response_model=DeckOut, status_code=201)
def create_deck(
    payload: DeckCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    deck = Deck(
        owner_id=current_user.id,
        title=payload.title,
        subtitle=payload.subtitle,
        color=payload.color,
    )
    deck.cards = [Card(question=card.question, answer=card.answer) for card in payload.cards]
    db.add(deck)
    db.commit()
    db.refresh(deck)
    return _deck_out(deck, {})


@router.post("/{deck_id}/cards", response_model=CardOut, status_code=201)
def add_card(
    deck_id: int,
    payload: CardCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    deck = _get_deck_or_404(db, deck_id)
    card = Card(deck_id=deck.id, question=payload.question, answer=payload.answer)
    db.add(card)
    db.commit()
    db.refresh(card)
    return CardOut(id=card.id, question=card.question, answer=card.answer, known=False)


@router.put("/{deck_id}/cards/{card_id}/progress", response_model=ProgressOut)
def set_progress(
    deck_id: int,
    card_id: int,
    payload: ProgressIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    card = db.get(Card, card_id)
    if not card or card.deck_id != deck_id:
        raise HTTPException(status_code=404, detail="Card not found")

    progress = _find_progress(db, current_user.id, card_id)
    if progress:
        progress.known = payload.known
    else:
        db.add(CardProgress(user_id=current_user.id, card_id=card_id, known=payload.known))
    try:
        db.commit()
    except IntegrityError:
        # Double tap: another request created this user's row for the card after
        # our lookup. The unique constraint stopped a duplicate; update that row.
        db.rollback()
        db.query(CardProgress).filter(
            CardProgress.user_id == current_user.id, CardProgress.card_id == card_id
        ).update({"known": payload.known})
        db.commit()
    return ProgressOut(card_id=card_id, known=payload.known)

@router.delete("/{deck_id}/progress", status_code=204)
def reset_progress(
    deck_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Start a deck over: clear only this user's known/unknown marks on it."""
    deck = _get_deck_or_404(db, deck_id)
    card_ids = [card.id for card in deck.cards]
    if card_ids:
        db.query(CardProgress).filter(
            CardProgress.user_id == current_user.id,
            CardProgress.card_id.in_(card_ids),
        ).delete(synchronize_session=False)
        db.commit()
    return Response(status_code=204)