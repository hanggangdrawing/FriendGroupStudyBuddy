import unittest

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database import Base
from backend.models.poll import PollVote
from backend.models.user import User
from backend.routes.polls import create_poll, list_polls, vote_poll
from backend.schemas.poll import PollCreate, VoteIn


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


class PollsTest(unittest.TestCase):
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

    def test_create_poll_returns_question_options_and_author(self):
        poll = create_poll(
            PollCreate(question="Next mock exam topic?", options=["Math", "Verbal"]),
            self.db,
            self.jho,
        )

        self.assertEqual(poll.question, "Next mock exam topic?")
        self.assertEqual([o.label for o in poll.options], ["Math", "Verbal"])
        self.assertEqual(poll.author.model_dump(), {
            "id": "jho", "name": "Jho", "role": "Member", "color": "#C9924A",
        })
        self.assertEqual(list_polls(self.db, self.jho)[0].id, poll.id)

    def test_polls_are_newest_first_and_options_are_trimmed(self):
        first = create_poll(PollCreate(question="First?", options=["A", "B"]), self.db, self.jho)
        second = create_poll(
            PollCreate(question="Second?", options=["  Math  ", "Verbal"]),
            self.db,
            self.jho,
        )

        self.assertEqual([p.id for p in list_polls(self.db, self.jho)], [second.id, first.id])
        self.assertEqual([o.label for o in second.options], ["Math", "Verbal"])

    def test_create_rejects_bad_questions_and_options(self):
        with self.assertRaises(ValidationError):
            PollCreate(question="   ", options=["A", "B"])
        with self.assertRaises(ValidationError):
            PollCreate(question="Too few?", options=["Only one"])
        with self.assertRaises(ValidationError):
            PollCreate(question="Blank option?", options=["A", "   "])
        with self.assertRaises(ValidationError):
            PollCreate(question="Duplicate?", options=["Math", " math "])

    def test_vote_records_voter_details(self):
        poll = create_poll(PollCreate(question="Pick?", options=["A", "B"]), self.db, self.jho)

        updated = vote_poll(poll.id, VoteIn(option_id=poll.options[0].id), self.db, self.jho)

        self.assertEqual(len(updated.options[0].votes), 1)
        self.assertEqual(updated.options[0].votes[0].id, "jho")
        self.assertEqual(updated.options[1].votes, [])

    def test_vote_replaces_previous_vote(self):
        poll = create_poll(PollCreate(question="Pick?", options=["A", "B"]), self.db, self.jho)

        vote_poll(poll.id, VoteIn(option_id=poll.options[0].id), self.db, self.jho)
        updated = vote_poll(poll.id, VoteIn(option_id=poll.options[1].id), self.db, self.jho)

        self.assertEqual(updated.options[0].votes, [])
        self.assertEqual([v.id for v in updated.options[1].votes], ["jho"])
        self.assertEqual(self.db.query(PollVote).count(), 1)

    def test_multiple_users_accumulate_votes(self):
        poll = create_poll(PollCreate(question="Pick?", options=["A", "B"]), self.db, self.jho)

        vote_poll(poll.id, VoteIn(option_id=poll.options[0].id), self.db, self.jho)
        updated = vote_poll(poll.id, VoteIn(option_id=poll.options[0].id), self.db, self.waren)

        self.assertEqual([v.id for v in updated.options[0].votes], ["jho", "waren"])

    def test_vote_rejects_option_from_another_poll(self):
        first = create_poll(PollCreate(question="First?", options=["A", "B"]), self.db, self.jho)
        second = create_poll(PollCreate(question="Second?", options=["C", "D"]), self.db, self.jho)

        with self.assertRaises(HTTPException) as raised:
            vote_poll(first.id, VoteIn(option_id=second.options[0].id), self.db, self.jho)

        self.assertEqual(raised.exception.status_code, 400)
        self.assertEqual(self.db.query(PollVote).count(), 0)

    def test_vote_rejects_unknown_poll_and_option(self):
        poll = create_poll(PollCreate(question="Pick?", options=["A", "B"]), self.db, self.jho)

        with self.assertRaises(HTTPException) as missing_poll:
            vote_poll(9999, VoteIn(option_id=poll.options[0].id), self.db, self.jho)
        self.assertEqual(missing_poll.exception.status_code, 404)

        with self.assertRaises(HTTPException) as missing_option:
            vote_poll(poll.id, VoteIn(option_id=9999), self.db, self.jho)
        self.assertEqual(missing_option.exception.status_code, 400)


if __name__ == "__main__":
    unittest.main()
