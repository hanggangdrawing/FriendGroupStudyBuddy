import unittest

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database import Base
from backend.models.user import User
from backend.routes.posts import create_post, list_posts, react_post
from backend.schemas.posts import PostCreate, ReactionIn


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


class PostsTest(unittest.TestCase):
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

    def test_create_post_trims_fields_and_returns_author(self):
        post = create_post(
            PostCreate(title="  Sprint update  ", body="  Shipped notes  "),
            self.db,
            self.jho,
        )

        self.assertEqual(post.title, "Sprint update")
        self.assertEqual(post.body, "Shipped notes")
        self.assertEqual(post.author.model_dump(), {
            "id": "jho", "name": "Jho", "role": "Member", "color": "#C9924A",
        })
        self.assertEqual(post.reactions, {})
        self.assertEqual(post.my_reactions, [])
        self.assertIsNotNone(post.created_at)
        self.assertEqual([p.id for p in list_posts(self.db, self.jho)], [post.id])

    def test_create_rejects_blank_and_too_long_fields(self):
        with self.assertRaises(ValidationError):
            PostCreate(title="   ", body="body")
        with self.assertRaises(ValidationError):
            PostCreate(title="Title", body="   ")
        with self.assertRaises(ValidationError):
            PostCreate(title="x" * 201, body="body")
        with self.assertRaises(ValidationError):
            PostCreate(title="Title", body="x" * 2001)

    def test_posts_are_listed_newest_first(self):
        first = create_post(PostCreate(title="First", body="one"), self.db, self.jho)
        second = create_post(PostCreate(title="Second", body="two"), self.db, self.waren)

        self.assertEqual([p.id for p in list_posts(self.db, self.jho)], [second.id, first.id])

    def test_react_toggles_emoji_and_reports_mine(self):
        post = create_post(PostCreate(title="Progress", body="Day 1"), self.db, self.jho)

        reacted = react_post(post.id, ReactionIn(emoji="🔥"), self.db, self.jho)
        self.assertEqual(reacted.reactions, {"🔥": 1})
        self.assertEqual(reacted.my_reactions, ["🔥"])

        reverted = react_post(post.id, ReactionIn(emoji="🔥"), self.db, self.jho)
        self.assertEqual(reverted.reactions, {})
        self.assertEqual(reverted.my_reactions, [])

    def test_reactions_aggregate_across_users_and_emojis(self):
        post = create_post(PostCreate(title="Progress", body="Day 1"), self.db, self.jho)

        react_post(post.id, ReactionIn(emoji="🔥"), self.db, self.jho)
        react_post(post.id, ReactionIn(emoji="🔥"), self.db, self.waren)
        updated = react_post(post.id, ReactionIn(emoji="📚"), self.db, self.waren)

        self.assertEqual(updated.reactions, {"🔥": 2, "📚": 1})
        self.assertEqual(updated.my_reactions, ["🔥", "📚"])
        other_view = list_posts(self.db, self.jho)[0]
        self.assertEqual(other_view.reactions, {"🔥": 2, "📚": 1})
        self.assertEqual(other_view.my_reactions, ["🔥"])

    def test_react_rejects_missing_post(self):
        with self.assertRaises(HTTPException) as missing:
            react_post(9999, ReactionIn(emoji="🔥"), self.db, self.jho)
        self.assertEqual(missing.exception.status_code, 404)

    def test_reaction_emoji_must_not_be_blank_or_too_long(self):
        with self.assertRaises(ValidationError):
            ReactionIn(emoji="   ")
        with self.assertRaises(ValidationError):
            ReactionIn(emoji="x" * 17)


if __name__ == "__main__":
    unittest.main()
