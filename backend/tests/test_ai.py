import os
import unittest
from unittest.mock import patch

from fastapi import HTTPException

from backend.routes.study import ai_ask, ai_cards
from backend.schemas.study import AskIn, CardsIn
from backend.services.ai import answer_question, configured, generate_cards

NOTES = """Photosynthesis converts light energy into chemical energy.
Chlorophyll absorbs red and blue light but reflects green light.
The light reactions happen in the thylakoid membrane of the chloroplast.
The Calvin cycle fixes carbon dioxide into glucose in the stroma.
"""


class StudyBuddyTest(unittest.TestCase):
    def setUp(self):
        # An empty key forces the offline path regardless of the dev machine.
        self.env = patch.dict(os.environ, {"AI_API_KEY": ""})
        self.env.start()

    def tearDown(self):
        self.env.stop()

    def test_not_configured_without_a_key(self):
        self.assertFalse(configured())

    def test_cards_are_built_from_the_notes(self):
        cards, mode = generate_cards(NOTES, 4)

        self.assertEqual(mode, "local")
        self.assertEqual(len(cards), 4)
        for card in cards:
            self.assertTrue(card["q"])
            self.assertTrue(card["a"])
            self.assertIn(card["a"].lower(), NOTES.lower())

    def test_cards_respect_the_count(self):
        cards, _ = generate_cards(NOTES, 3)
        self.assertEqual(len(cards), 3)

    def test_definition_lines_become_questions(self):
        cards, _ = generate_cards(
            "Mitochondria: the powerhouse of the cell and site of respiration.", 3
        )
        self.assertEqual(cards[0]["q"], "What is Mitochondria?")
        self.assertIn("powerhouse", cards[0]["a"])

    def test_short_input_is_rejected(self):
        with self.assertRaises(ValueError):
            generate_cards("Python list comprehensions", 3)

    def test_answer_quotes_the_notes(self):
        answer, mode = answer_question("What does chlorophyll absorb?", NOTES)

        self.assertEqual(mode, "local")
        self.assertIn("Chlorophyll", answer)

    def test_answer_without_notes_explains_the_missing_key(self):
        answer, _ = answer_question("What is recursion?", "")

        self.assertIn("AI isn't configured", answer)
        self.assertIn("AI_API_KEY", answer)


class StudyBuddyRoutesTest(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {"AI_API_KEY": ""})
        self.env.start()

    def tearDown(self):
        self.env.stop()

    def test_cards_route_returns_cards_and_mode(self):
        result = ai_cards(CardsIn(text=NOTES, count=3), current_user=None)

        self.assertEqual(result.mode, "local")
        self.assertEqual(len(result.cards), 3)

    def test_cards_route_rejects_unusable_text(self):
        with self.assertRaises(HTTPException) as caught:
            ai_cards(CardsIn(text="Python", count=3), current_user=None)

        self.assertEqual(caught.exception.status_code, 422)

    def test_ask_route_returns_an_answer(self):
        result = ai_ask(AskIn(question="What does chlorophyll absorb?", context=NOTES), current_user=None)

        self.assertEqual(result.mode, "local")
        self.assertIn("Chlorophyll", result.answer)


if __name__ == "__main__":
    unittest.main()
