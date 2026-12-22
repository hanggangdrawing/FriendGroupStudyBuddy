from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.deck import Card, CardProgress, Deck
from backend.models.user import User
from backend.schemas.decks import (
    DECK_COLORS,
    CardIn,
    CardOut,
    DeckCreate,
    DeckDetail,
    DeckSummary,
    ProgressIn,
    ProgressOut,
)
from backend.schemas.user import UserPublic
from backend.security import get_current_user

router = APIRouter()


def _deck_or_404(db: Session, deck_id: int) -> Deck:
    deck = db.get(Deck, deck_id)
    if not deck:
        raise HTTPException(status_code=404, detail="Deck not found")
    return deck


def _marks(db: Session, user_id: str, card_ids: list[int]) -> dict[int, bool]:
    """This user's known/unknown mark for each of these cards."""
    if not card_ids:
        return {}
    rows = (
        db.query(CardProgress.card_id, CardProgress.known)
        .filter(CardProgress.user_id == user_id, CardProgress.card_id.in_(card_ids))
        .all()
    )
    return dict(rows)


def _summary(deck: Deck, card_count: int, known_count: int) -> dict:
    return dict(
        id=deck.id,
        title=deck.title,
        subtitle=deck.subtitle,
        color=deck.color,
        owner=UserPublic.model_validate(deck.owner),
        card_count=card_count,
        known_count=known_count,
        created_at=deck.created_at,
    )


def _detail(db: Session, deck: Deck, user: User) -> DeckDetail:
    marks = _marks(db, user.id, [card.id for card in deck.cards])
    cards = [
        CardOut(id=c.id, question=c.question, answer=c.answer, known=marks.get(c.id))
        for c in deck.cards
    ]
    return DeckDetail(
        **_summary(deck, len(cards), sum(1 for known in marks.values() if known)),
        cards=cards,
    )


@router.get("", response_model=list[DeckSummary])
def list_decks(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """All decks, newest first, with this user's known count."""
    decks = db.query(Deck).order_by(Deck.created_at.desc(), Deck.id.desc()).all()
    card_counts = dict(
        db.query(Card.deck_id, func.count(Card.id)).group_by(Card.deck_id).all()
    )
    known_counts = dict(
        db.query(Card.deck_id, func.count(CardProgress.id))
        .join(CardProgress, CardProgress.card_id == Card.id)
        .filter(CardProgress.user_id == current_user.id, CardProgress.known.is_(True))
        .group_by(Card.deck_id)
        .all()
    )
    return [
        DeckSummary(**_summary(d, card_counts.get(d.id, 0), known_counts.get(d.id, 0)))
        for d in decks
    ]


@router.post("", response_model=DeckDetail, status_code=201)
def create_deck(
    payload: DeckCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    color = payload.color
    if color is None:
        # Rotate through the palette so neighbouring decks look different.
        color = DECK_COLORS[db.query(Deck).count() % len(DECK_COLORS)]
    deck = Deck(
        owner_id=current_user.id,
        title=payload.title,
        subtitle=payload.subtitle,
        color=color,
        cards=[Card(question=c.question, answer=c.answer) for c in payload.cards],
    )
    db.add(deck)
    db.commit()
    db.refresh(deck)
    return _detail(db, deck, current_user)


@router.get("/{deck_id}", response_model=DeckDetail)
def get_deck(
    deck_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return _detail(db, _deck_or_404(db, deck_id), current_user)


@router.post("/{deck_id}/cards", response_model=CardOut, status_code=201)
def add_card(
    deck_id: int,
    payload: CardIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    deck = _deck_or_404(db, deck_id)
    if deck.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the deck owner can add cards")
    card = Card(deck_id=deck.id, question=payload.question, answer=payload.answer)
    db.add(card)
    db.commit()
    db.refresh(card)
    return CardOut(id=card.id, question=card.question, answer=card.answer)


@router.put("/{deck_id}/cards/{card_id}/progress", response_model=ProgressOut)
def mark_card(
    deck_id: int,
    card_id: int,
    payload: ProgressIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Mark a card known/unknown for this user. Marking again replaces the old mark."""
    card = db.get(Card, card_id)
    if not card or card.deck_id != deck_id:
        raise HTTPException(status_code=404, detail="Card not found in this deck")

    progress = (
        db.query(CardProgress)
        .filter(CardProgress.user_id == current_user.id, CardProgress.card_id == card.id)
        .first()
    )
    if progress:
        progress.known = payload.known
    else:
        db.add(CardProgress(user_id=current_user.id, card_id=card.id, known=payload.known))
    try:
        db.commit()
    except IntegrityError:
        # Two marks at once (double tap): the other request created the row first.
        db.rollback()
        db.query(CardProgress).filter(
            CardProgress.user_id == current_user.id, CardProgress.card_id == card.id
        ).update({"known": payload.known})
        db.commit()
    return ProgressOut(card_id=card.id, known=payload.known)


@router.delete("/{deck_id}/progress", status_code=204)
def reset_progress(
    deck_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Clear this user's marks on a deck so they can start over."""
    deck = _deck_or_404(db, deck_id)
    card_ids = [card.id for card in deck.cards]
    if card_ids:
        db.query(CardProgress).filter(
            CardProgress.user_id == current_user.id, CardProgress.card_id.in_(card_ids)
        ).delete(synchronize_session=False)
        db.commit()
    return Response(status_code=204)