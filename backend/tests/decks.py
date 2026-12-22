import unittest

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
    mark_card,
    reset_progress,
)
from backend.schemas.decks import DECK_COLORS, CardIn, DeckCreate, ProgressIn


def make_user(user_id):
    return User(
        id=user_id,
        username=user_id,
        email=f"{user_id}@example.com",
        password_hash="x",
        display_name=user_id.title(),
        role="Member",
        color="#C9924A",
    )


class DecksTest(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://")
        Base.metadata.create_all(engine)
        self.db = sessionmaker(bind=engine)()
        self.db.add_all([make_user("jho"), make_user("waren")])
        self.db.commit()
        self.jho = self.db.get(User, "jho")
        self.waren = self.db.get(User, "waren")

    def tearDown(self):
        self.db.close()

    def make_deck(self, owner=None, cards=2, **fields):
        payload = DeckCreate(
            title=fields.pop("title", "Python basics"),
            cards=[CardIn(question=f"Q{i}", answer=f"A{i}") for i in range(cards)],
            **fields,
        )
        return create_deck(payload, self.db, owner or self.jho)

    def mark(self, deck, card_index, known, user=None):
        return mark_card(deck.id, deck.cards[card_index].id, ProgressIn(known=known),
                         self.db, user or self.jho)

    # --- creating -------------------------------------------------------

    def test_create_deck_with_cards_and_trims_text(self):
        deck = create_deck(
            DeckCreate(
                title="  English Vocab  ",
                subtitle="  Set 4  ",
                cards=[CardIn(question="  Ubiquitous ", answer=" Everywhere. ")],
            ),
            self.db,
            self.jho,
        )

        self.assertEqual((deck.title, deck.subtitle), ("English Vocab", "Set 4"))
        self.assertEqual(deck.owner.id, "jho")
        self.assertEqual(deck.card_count, 1)
        self.assertEqual(deck.known_count, 0)
        self.assertEqual((deck.cards[0].question, deck.cards[0].answer), ("Ubiquitous", "Everywhere."))
        self.assertIsNone(deck.cards[0].known)

    def test_empty_deck_is_allowed(self):
        deck = self.make_deck(cards=0)
        self.assertEqual(deck.card_count, 0)
        self.assertEqual(deck.cards, [])

    def test_color_defaults_rotate_through_palette(self):
        colors = [self.make_deck().color for _ in range(len(DECK_COLORS) + 1)]
        self.assertEqual(colors[:-1], DECK_COLORS)
        self.assertEqual(colors[-1], DECK_COLORS[0])

    def test_custom_color_is_kept(self):
        self.assertEqual(self.make_deck(color="#123ABC").color, "#123ABC")

    def test_invalid_input_rejected(self):
        bad = [
            dict(title="   "),
            dict(title="x", color="red"),
            dict(title="x", cards=[{"question": " ", "answer": "a"}]),
            dict(title="x", cards=[{"question": "q", "answer": "a"}] * 101),
        ]
        for fields in bad:
            with self.subTest(fields=fields), self.assertRaises(ValidationError):
                DeckCreate(**fields)

    # --- listing and opening -------------------------------------------

    def test_list_is_newest_first_with_counts(self):
        older = self.make_deck(title="Older", cards=3)
        newer = self.make_deck(title="Newer", cards=1)

        rows = list_decks(self.db, self.jho)

        self.assertEqual([d.id for d in rows], [newer.id, older.id])
        self.assertEqual({d.title: d.card_count for d in rows}, {"Older": 3, "Newer": 1})

    def test_decks_are_shared_but_progress_is_per_user(self):
        deck = self.make_deck(cards=3)
        self.mark(deck, 0, True)
        self.mark(deck, 1, False)

        mine = get_deck(deck.id, self.db, self.jho)
        theirs = get_deck(deck.id, self.db, self.waren)

        self.assertEqual([c.known for c in mine.cards], [True, False, None])
        self.assertEqual(mine.known_count, 1)
        self.assertEqual([c.known for c in theirs.cards], [None, None, None])
        self.assertEqual(list_decks(self.db, self.waren)[0].known_count, 0)
        self.assertEqual(list_decks(self.db, self.jho)[0].known_count, 1)

    def test_unknown_deck_is_404(self):
        with self.assertRaises(HTTPException) as raised:
            get_deck(999, self.db, self.jho)
        self.assertEqual(raised.exception.status_code, 404)

    # --- adding cards ---------------------------------------------------

    def test_owner_can_add_cards(self):
        deck = self.make_deck(cards=1)

        card = add_card(deck.id, CardIn(question="New Q", answer="New A"), self.db, self.jho)

        self.assertEqual(card.question, "New Q")
        self.assertEqual([c.question for c in get_deck(deck.id, self.db, self.jho).cards], ["Q0", "New Q"])

    def test_only_owner_can_add_cards(self):
        deck = self.make_deck()

        with self.assertRaises(HTTPException) as raised:
            add_card(deck.id, CardIn(question="q", answer="a"), self.db, self.waren)

        self.assertEqual(raised.exception.status_code, 403)
        self.assertEqual(get_deck(deck.id, self.db, self.jho).card_count, 2)

    # --- progress -------------------------------------------------------

    def test_marking_again_replaces_the_mark(self):
        deck = self.make_deck()
        self.mark(deck, 0, False)
        result = self.mark(deck, 0, True)

        self.assertEqual((result.card_id, result.known), (deck.cards[0].id, True))
        self.assertEqual(self.db.query(CardProgress).count(), 1)
        self.assertEqual(get_deck(deck.id, self.db, self.jho).cards[0].known, True)

    def test_progress_survives_a_new_session(self):
        # "see their progress after reloading": a fresh DB session sees the marks.
        deck = self.make_deck()
        self.mark(deck, 1, True)
        fresh = sessionmaker(bind=self.db.get_bind())()

        self.assertEqual(get_deck(deck.id, fresh, fresh.get(User, "jho")).known_count, 1)
        fresh.close()

    def test_card_must_belong_to_the_deck(self):
        deck_a = self.make_deck()
        deck_b = self.make_deck()

        with self.assertRaises(HTTPException) as raised:
            mark_card(deck_a.id, deck_b.cards[0].id, ProgressIn(known=True), self.db, self.jho)

        self.assertEqual(raised.exception.status_code, 404)
        self.assertEqual(self.db.query(CardProgress).count(), 0)

    def test_reset_clears_only_my_marks_on_that_deck(self):
        deck = self.make_deck()
        other = self.make_deck()
        self.mark(deck, 0, True)
        self.mark(deck, 0, True, self.waren)
        self.mark(other, 0, True)

        reset_progress(deck.id, self.db, self.jho)

        self.assertEqual(get_deck(deck.id, self.db, self.jho).known_count, 0)
        self.assertEqual(get_deck(deck.id, self.db, self.waren).known_count, 1)
        self.assertEqual(get_deck(other.id, self.db, self.jho).known_count, 1)


if __name__ == "__main__":
    unittest.main()