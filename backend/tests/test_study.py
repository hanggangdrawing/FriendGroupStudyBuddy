import json
import unittest
from pathlib import Path

from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from backend.database import Base
from backend.models.attempt import QuizAnswer
from backend.models.question import Question
from backend.models.user import User
from backend.routes.study import answer, get_progress, list_questions
from backend.schemas.study import AnswerIn, QuestionOut


def make_user(user_id="jho"):
    return User(
        id=user_id,
        username=user_id,
        email=f"{user_id}@example.com",
        password_hash="x",
        display_name=user_id.title(),
        role="Member",
        color="#C9924A",
    )


class StudyQuestionsTest(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://")
        Base.metadata.create_all(engine)
        self.db = sessionmaker(bind=engine)()
        self.db.add_all([
            Question(id="numerical-01", category="numerical", prompt="1 + 1?",
                     choices=["1", "2", "3", "4"], answer_index=1, explanation="1 + 1 = 2."),
            Question(id="numerical-02", category="numerical", prompt="2 + 2?",
                     choices=["1", "2", "3", "4"], answer_index=3, explanation="2 + 2 = 4."),
            Question(id="verbal-01", category="verbal", prompt="Pick a synonym.",
                     choices=["a", "b", "c", "d"], answer_index=0, explanation="a"),
        ])
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def test_returns_only_requested_category(self):
        rows = list_questions("numerical", 10, self.db)
        self.assertEqual({q.category for q in rows}, {"numerical"})

    def test_respects_limit(self):
        rows = list_questions("numerical", 1, self.db)
        self.assertEqual(len(rows), 1)

    def test_unknown_category_returns_empty(self):
        self.assertEqual(list_questions("nope", 10, self.db), [])

    def test_answer_key_is_not_sent_to_the_client(self):
        row = QuestionOut.model_validate(list_questions("numerical", 1, self.db)[0]).model_dump()
        self.assertNotIn("answer_index", row)
        self.assertNotIn("explanation", row)


class QuizProgressTest(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://")
        Base.metadata.create_all(engine)
        self.db = sessionmaker(bind=engine)()
        self.db.add_all([
            make_user("jho"),
            make_user("waren"),
            Question(id="numerical-01", category="numerical", prompt="1 + 1?",
                     choices=["1", "2", "3", "4"], answer_index=1, explanation="2."),
            Question(id="numerical-02", category="numerical", prompt="2 + 2?",
                     choices=["1", "2", "3", "4"], answer_index=3, explanation="4."),
            Question(id="verbal-01", category="verbal", prompt="Pick a synonym.",
                     choices=["a", "b", "c", "d"], answer_index=0, explanation="a"),
        ])
        self.db.commit()
        self.user = self.db.get(User, "jho")

    def tearDown(self):
        self.db.close()

    def answer(self, question_id, choice_index, user=None):
        return answer(AnswerIn(question_id=question_id, choice_index=choice_index), self.db, user)

    def test_server_grades_the_answer(self):
        right = self.answer("numerical-01", 1)
        wrong = self.answer("numerical-01", 0)

        self.assertTrue(right.correct)
        self.assertFalse(wrong.correct)
        self.assertEqual(wrong.answer_index, 1)
        self.assertEqual(wrong.explanation, "2.")

    def test_progress_groups_by_category(self):
        self.answer("numerical-01", 1, self.user)  # correct
        self.answer("numerical-02", 0, self.user)  # wrong
        self.answer("verbal-01", 2, self.user)     # wrong

        progress = {row.category: row for row in get_progress(self.db, self.user)}
        self.assertEqual(progress["numerical"].answered, 2)
        self.assertEqual(progress["numerical"].correct, 1)
        self.assertEqual(progress["numerical"].unlocked, 2)
        self.assertEqual(progress["numerical"].mastery_pct, 50)
        self.assertEqual(progress["verbal"].mastery_pct, 0)

    def test_only_first_answer_counts(self):
        first = self.answer("numerical-01", 0, self.user)   # wrong
        retake = self.answer("numerical-01", 1, self.user)  # right, but a repeat

        self.assertTrue(first.recorded)
        self.assertIsNone(first.not_recorded_reason)
        self.assertTrue(retake.correct)  # still graded for feedback
        self.assertFalse(retake.recorded)
        self.assertEqual(retake.not_recorded_reason, "already_answered")
        self.assertEqual(self.db.query(QuizAnswer).count(), 1)

        progress = get_progress(self.db, self.user)[0]
        self.assertEqual((progress.answered, progress.correct, progress.mastery_pct), (1, 0, 0))

    def test_retaking_cannot_inflate_progress(self):
        for _ in range(5):
            self.answer("numerical-01", 1, self.user)

        progress = get_progress(self.db, self.user)[0]
        self.assertEqual((progress.answered, progress.correct), (1, 1))

    def test_repeat_rule_is_per_user(self):
        self.answer("numerical-01", 1, self.db.get(User, "waren"))

        self.assertTrue(self.answer("numerical-01", 1, self.user).recorded)

    def test_database_rejects_duplicate_rows(self):
        self.db.add(QuizAnswer(user_id="jho", question_id="numerical-01", correct=True))
        self.db.commit()
        self.db.add(QuizAnswer(user_id="jho", question_id="numerical-01", correct=False))

        with self.assertRaises(IntegrityError):
            self.db.commit()
        self.db.rollback()

    def test_double_tap_race_is_not_counted_twice(self):
        # Simulate another request saving the same answer between our check and insert.
        with patch("backend.routes.study._already_answered", return_value=False):
            self.answer("numerical-01", 1, self.user)
            result = self.answer("numerical-01", 1, self.user)

        self.assertFalse(result.recorded)
        self.assertEqual(result.not_recorded_reason, "already_answered")
        self.assertEqual(self.db.query(QuizAnswer).count(), 1)

    def test_progress_is_per_user(self):
        self.answer("numerical-01", 1, self.db.get(User, "waren"))

        self.assertEqual(get_progress(self.db, self.user), [])

    def test_anonymous_answer_is_graded_but_not_saved(self):
        result = self.answer("numerical-01", 1)

        self.assertTrue(result.correct)
        self.assertFalse(result.recorded)
        self.assertEqual(result.not_recorded_reason, "offline")
        self.assertEqual(self.db.query(QuizAnswer).count(), 0)

    def test_signed_in_answer_is_saved(self):
        self.assertTrue(self.answer("numerical-01", 1, self.user).recorded)
        self.assertEqual(self.db.query(QuizAnswer).count(), 1)

    def test_unknown_question_rejected(self):
        with self.assertRaises(HTTPException) as raised:
            self.answer("nope", 0, self.user)

        self.assertEqual(raised.exception.status_code, 404)
        self.assertEqual(self.db.query(QuizAnswer).count(), 0)

    def test_out_of_range_choice_rejected(self):
        with self.assertRaises(HTTPException) as raised:
            self.answer("numerical-01", 9, self.user)

        self.assertEqual(raised.exception.status_code, 422)
        self.assertEqual(self.db.query(QuizAnswer).count(), 0)


class QuestionBankFileTest(unittest.TestCase):
    def test_bank_is_valid(self):
        path = Path(__file__).parent.parent / "scripts" / "questions.json"
        data = json.loads(path.read_text(encoding="utf-8"))

        categories = {"numerical", "analytical", "verbal", "clerical", "general"}
        self.assertEqual(len(data), 50)
        self.assertEqual(len({q["id"] for q in data}), len(data))
        for q in data:
            with self.subTest(q["id"]):
                self.assertIn(q["category"], categories)
                self.assertEqual(len(q["choices"]), 4)
                self.assertTrue(0 <= q["answer_index"] < 4)
                self.assertTrue(q["explanation"])


if __name__ == "__main__":
    unittest.main()