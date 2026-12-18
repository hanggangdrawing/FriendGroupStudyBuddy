import unittest

from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database import Base
from backend.models.user import User  # noqa: F401 - registers users table
from backend.routes.chat import list_messages, send_message
from backend.schemas.chat import ChatMessageCreate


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


class ChatTest(unittest.TestCase):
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

    def test_send_message_returns_trimmed_text_and_author(self):
        message = send_message(ChatMessageCreate(text="  hello cabin  "), self.db, self.jho)

        self.assertEqual(message.text, "hello cabin")
        self.assertEqual(message.author.model_dump(), {
            "id": "jho", "name": "Jho", "role": "Member", "color": "#C9924A",
        })
        self.assertIsNotNone(message.created_at)

    def test_list_messages_returns_oldest_first(self):
        first = send_message(ChatMessageCreate(text="first"), self.db, self.jho)
        second = send_message(ChatMessageCreate(text="second"), self.db, self.waren)

        messages = list_messages(self.db, self.jho)

        self.assertEqual([m.id for m in messages], [first.id, second.id])
        self.assertEqual([m.author.id for m in messages], ["jho", "waren"])

    def test_list_messages_empty_chat(self):
        self.assertEqual(list_messages(self.db, self.jho), [])

    def test_rejects_blank_and_too_long_text(self):
        with self.assertRaises(ValidationError):
            ChatMessageCreate(text="   ")
        with self.assertRaises(ValidationError):
            ChatMessageCreate(text="x" * 2001)


if __name__ == "__main__":
    unittest.main()
