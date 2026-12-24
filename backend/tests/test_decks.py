import unittest
from unittest.mock import patch

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database import Base
from backend.models.deck import CardProgress
from backend.models.user import User
from backend.routes.decks import (
    add_card,
    create_deck,
    get_deck,
    list_decks,
    reset_progress,
    set_progress,
)
from backend.schemas.decks import CardCreate, DeckCreate, ProgressIn


def make_user(user_id, display_name=None):
    return User(
        id=user_id,
        username=user_id,
        email=f"{user_id}@example.com",
        password_hash="x",
        display_name=display_name or user_id.title(),
        role="Member",
        color="#C9924A",
    )


class DecksTest(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://")
        Base.metadata.create_all(engine)
        self.db = sessionmaker(bind=engine)()
        self.db.add_all([make_user("jho", "Jho"), make_user("waren", "Waren")])
        self.db.commit()
        self.jho = self.db.get(User, "jho")
        self.waren = self.db.get(User, "waren")

    def tearDown(self):
        self.db.close()

    def test_create_deck_returns_trimmed_fields_owner_and_cards(self):
        deck = create_deck(
            DeckCreate(
                title="  Python  ",
                subtitle="  basics  ",
                color="#6E7B4F",
                cards=[CardCreate(question="  What is a list?  ", answer="  An ordered collection.  ")],
            ),
            self.db,
            self.jho,
        )

        self.assertEqual(deck.title, "Python")
        self.assertEqual(deck.subtitle, "basics")
        self.assertEqual(deck.color, "#6E7B4F")
        self.assertEqual(deck.owner.model_dump(), {
            "id": "jho", "name": "Jho", "role": "Member", "color": "#C9924A",
        })
        self.assertEqual(deck.cards[0].question, "What is a list?")
        self.assertEqual(deck.cards[0].answer, "An ordered collection.")
        self.assertFalse(deck.cards[0].known)
        self.assertEqual([d.id for d in list_decks(self.db, self.jho)], [deck.id])

    def test_create_rejects_blank_fields_and_bad_color(self):
        with self.assertRaises(ValidationError):
            DeckCreate(title="   ")
        with self.assertRaises(ValidationError):
            DeckCreate(title="Deck", cards=[CardCreate(question="   ", answer="A")])
        with self.assertRaises(ValidationError):
            DeckCreate(title="Deck", cards=[CardCreate(question="Q", answer="   ")])
        with self.assertRaises(ValidationError):
            DeckCreate(title="Deck", color="blue")

    def test_add_card_and_get_deck(self):
        deck = create_deck(DeckCreate(title="Empty deck"), self.db, self.jho)

        card = add_card(
            deck.id,
            CardCreate(question="Q1", answer="A1"),
            self.db,
            self.waren,
        )

        loaded = get_deck(deck.id, self.db, self.jho)
        self.assertEqual(card.question, "Q1")
        self.assertEqual([c.id for c in loaded.cards], [card.id])

    def test_progress_is_per_user_and_persists(self):
        deck = create_deck(
            DeckCreate(title="Deck", cards=[CardCreate(question="Q", answer="A")]),
            self.db,
            self.jho,
        )
        card = deck.cards[0]

        set_progress(deck.id, card.id, ProgressIn(known=True), self.db, self.jho)

        self.assertTrue(get_deck(deck.id, self.db, self.jho).cards[0].known)
        self.assertFalse(get_deck(deck.id, self.db, self.waren).cards[0].known)

        set_progress(deck.id, card.id, ProgressIn(known=False), self.db, self.jho)
        self.assertFalse(get_deck(deck.id, self.db, self.jho).cards[0].known)

    def test_double_tap_on_progress_does_not_crash(self):
        # Two quick taps: both requests see "no progress row yet" and both try to
        # insert one. The second insert hits the unique constraint; it should
        # update the row instead of returning a 500.
        deck = create_deck(
            DeckCreate(title="Deck", cards=[CardCreate(question="Q", answer="A")]),
            self.db,
            self.jho,
        )
        card = deck.cards[0]
        set_progress(deck.id, card.id, ProgressIn(known=False), self.db, self.jho)

        with patch("backend.routes.decks._find_progress", return_value=None):
            result = set_progress(deck.id, card.id, ProgressIn(known=True), self.db, self.jho)

        self.assertEqual((result.card_id, result.known), (card.id, True))
        self.assertEqual(self.db.query(CardProgress).count(), 1)
        self.assertTrue(get_deck(deck.id, self.db, self.jho).cards[0].known)

    def test_progress_rejects_card_from_another_deck_and_missing(self):
        first = create_deck(
            DeckCreate(title="First", cards=[CardCreate(question="Q1", answer="A1")]),
            self.db,
            self.jho,
        )
        second = create_deck(
            DeckCreate(title="Second", cards=[CardCreate(question="Q2", answer="A2")]),
            self.db,
            self.jho,
        )

        with self.assertRaises(HTTPException) as wrong_deck:
            set_progress(first.id, second.cards[0].id, ProgressIn(known=True), self.db, self.jho)
        self.assertEqual(wrong_deck.exception.status_code, 404)

        with self.assertRaises(HTTPException) as missing_card:
            set_progress(first.id, 9999, ProgressIn(known=True), self.db, self.jho)
        self.assertEqual(missing_card.exception.status_code, 404)

    def test_reset_clears_only_my_marks_on_that_deck(self):
        deck = create_deck(
            DeckCreate(title="Deck", cards=[
                CardCreate(question="Q1", answer="A1"),
                CardCreate(question="Q2", answer="A2"),
            ]),
            self.db,
            self.jho,
        )
        other = create_deck(
            DeckCreate(title="Other", cards=[CardCreate(question="Q", answer="A")]),
            self.db,
            self.jho,
        )
        for card in deck.cards:
            set_progress(deck.id, card.id, ProgressIn(known=True), self.db, self.jho)
        set_progress(deck.id, deck.cards[0].id, ProgressIn(known=True), self.db, self.waren)
        set_progress(other.id, other.cards[0].id, ProgressIn(known=True), self.db, self.jho)

        response = reset_progress(deck.id, self.db, self.jho)

        self.assertEqual(response.status_code, 204)
        self.assertEqual([c.known for c in get_deck(deck.id, self.db, self.jho).cards], [False, False])
        self.assertTrue(get_deck(deck.id, self.db, self.waren).cards[0].known)  # theirs kept
        self.assertTrue(get_deck(other.id, self.db, self.jho).cards[0].known)  # other deck kept
        self.assertEqual(self.db.query(CardProgress).count(), 2)

    def test_reset_empty_deck_and_unknown_deck(self):
        empty = create_deck(DeckCreate(title="Empty"), self.db, self.jho)
        self.assertEqual(reset_progress(empty.id, self.db, self.jho).status_code, 204)

        with self.assertRaises(HTTPException) as raised:
            reset_progress(9999, self.db, self.jho)
        self.assertEqual(raised.exception.status_code, 404)

    def test_get_unknown_deck_rejected(self):
        with self.assertRaises(HTTPException) as missing:
            get_deck(9999, self.db, self.jho)
        self.assertEqual(missing.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()