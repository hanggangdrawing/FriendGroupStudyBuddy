import unittest

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database import Base
from backend.models.user import User
from backend.routes.notes import create_note, list_notes, update_note
from backend.schemas.notes import NoteCreate, NoteUpdate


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


class NotesTest(unittest.TestCase):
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

    def test_create_note_returns_trimmed_fields_and_author(self):
        note = create_note(
            NoteCreate(title="  Sprint plan  ", body="  ## Goals\n- one  ", pinned=True),
            self.db,
            self.jho,
        )

        self.assertEqual(note.title, "Sprint plan")
        self.assertEqual(note.body, "## Goals\n- one")
        self.assertTrue(note.pinned)
        self.assertEqual(note.author.model_dump(), {
            "id": "jho", "name": "Jho", "role": "Member", "color": "#C9924A",
        })
        self.assertIsNotNone(note.updated_at)
        self.assertEqual([n.id for n in list_notes(self.db, self.jho)], [note.id])

    def test_notes_are_pinned_first_then_newest(self):
        first = create_note(NoteCreate(title="First", body="one"), self.db, self.jho)
        pinned = create_note(NoteCreate(title="Pinned", body="two", pinned=True), self.db, self.jho)
        last = create_note(NoteCreate(title="Last", body="three"), self.db, self.jho)

        self.assertEqual(
            [n.id for n in list_notes(self.db, self.jho)],
            [pinned.id, last.id, first.id],
        )

    def test_create_rejects_blank_and_too_long_fields(self):
        with self.assertRaises(ValidationError):
            NoteCreate(title="   ", body="body")
        with self.assertRaises(ValidationError):
            NoteCreate(title="Title", body="   ")
        with self.assertRaises(ValidationError):
            NoteCreate(title="x" * 201, body="body")
        with self.assertRaises(ValidationError):
            NoteCreate(title="Title", body="x" * 20001)

    def test_update_note_changes_fields(self):
        note = create_note(NoteCreate(title="Draft", body="old"), self.db, self.jho)

        updated = update_note(
            note.id,
            NoteUpdate(title="  Final  ", body="  new body  ", pinned=True),
            self.db,
            self.jho,
        )

        self.assertEqual(updated.title, "Final")
        self.assertEqual(updated.body, "new body")
        self.assertTrue(updated.pinned)
        self.assertEqual(updated.author.id, "jho")

    def test_update_rejects_blank_fields(self):
        note = create_note(NoteCreate(title="Draft", body="old"), self.db, self.jho)

        with self.assertRaises(ValidationError):
            NoteUpdate(title="   ")
        with self.assertRaises(ValidationError):
            NoteUpdate(body="   ")

    def test_update_ignores_explicit_nulls(self):
        note = create_note(NoteCreate(title="Draft", body="old"), self.db, self.jho)

        updated = update_note(
            note.id,
            NoteUpdate(title=None, body=None, pinned=None),
            self.db,
            self.jho,
        )

        self.assertEqual(updated.title, "Draft")
        self.assertEqual(updated.body, "old")
        self.assertFalse(updated.pinned)

    def test_update_rejects_other_author_and_missing_note(self):
        note = create_note(NoteCreate(title="Draft", body="old"), self.db, self.jho)

        with self.assertRaises(HTTPException) as forbidden:
            update_note(note.id, NoteUpdate(title="Hijack"), self.db, self.waren)
        self.assertEqual(forbidden.exception.status_code, 403)

        with self.assertRaises(HTTPException) as missing:
            update_note(9999, NoteUpdate(title="Ghost"), self.db, self.jho)
        self.assertEqual(missing.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
