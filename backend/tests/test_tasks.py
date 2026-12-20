import unittest

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database import Base
from backend.models.user import User
from backend.routes.tasks import create_task, list_tasks, update_task
from backend.schemas.tasks import TaskCreate, TaskUpdate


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


class TasksTest(unittest.TestCase):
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

    def test_create_task_defaults_to_creator_todo_and_trims_title(self):
        task = create_task(TaskCreate(title="  Ship kanban  "), self.db, self.jho)

        self.assertEqual(task.title, "Ship kanban")
        self.assertEqual(task.status, "todo")
        self.assertEqual(task.author.model_dump(), {
            "id": "jho", "name": "Jho", "role": "Member", "color": "#C9924A",
        })
        self.assertEqual(task.assignee.id, "jho")
        self.assertIsNotNone(task.created_at)
        self.assertEqual([t.id for t in list_tasks(self.db, self.jho)], [task.id])

    def test_create_task_accepts_status_and_assignee(self):
        task = create_task(
            TaskCreate(title="Review PR", status="doing", assignee="waren"),
            self.db,
            self.jho,
        )

        self.assertEqual(task.status, "doing")
        self.assertEqual(task.assignee.model_dump()["id"], "waren")
        self.assertEqual(task.author.id, "jho")

    def test_create_rejects_blank_too_long_title_and_bad_status(self):
        with self.assertRaises(ValidationError):
            TaskCreate(title="   ")
        with self.assertRaises(ValidationError):
            TaskCreate(title="x" * 201)
        with self.assertRaises(ValidationError):
            TaskCreate(title="Task", status="shipped")

    def test_create_rejects_unknown_assignee(self):
        with self.assertRaises(HTTPException) as bad:
            create_task(TaskCreate(title="Task", assignee="ghost"), self.db, self.jho)
        self.assertEqual(bad.exception.status_code, 400)

    def test_list_tasks_newest_first(self):
        first = create_task(TaskCreate(title="First"), self.db, self.jho)
        second = create_task(TaskCreate(title="Second"), self.db, self.waren)

        self.assertEqual([t.id for t in list_tasks(self.db, self.jho)], [second.id, first.id])

    def test_update_task_edits_title_status_and_assignee(self):
        task = create_task(TaskCreate(title="Draft"), self.db, self.jho)

        updated = update_task(
            task.id,
            TaskUpdate(title="  Final  ", status="done", assignee="waren"),
            self.db,
            self.waren,
        )

        self.assertEqual(updated.title, "Final")
        self.assertEqual(updated.status, "done")
        self.assertEqual(updated.assignee.id, "waren")
        self.assertEqual(updated.author.id, "jho")

    def test_update_can_clear_assignee_and_ignores_explicit_nulls(self):
        task = create_task(TaskCreate(title="Draft", assignee="waren"), self.db, self.jho)

        cleared = update_task(
            task.id,
            TaskUpdate(title=None, status=None, assignee=None),
            self.db,
            self.jho,
        )

        self.assertEqual(cleared.title, "Draft")
        self.assertEqual(cleared.status, "todo")
        self.assertIsNone(cleared.assignee)

    def test_update_rejects_unknown_assignee_missing_task_and_bad_status(self):
        task = create_task(TaskCreate(title="Draft"), self.db, self.jho)

        with self.assertRaises(ValidationError):
            TaskUpdate(status="shipped")
        with self.assertRaises(ValidationError):
            TaskUpdate(title="   ")
        with self.assertRaises(HTTPException) as bad_assignee:
            update_task(task.id, TaskUpdate(assignee="ghost"), self.db, self.jho)
        self.assertEqual(bad_assignee.exception.status_code, 400)
        with self.assertRaises(HTTPException) as missing:
            update_task(9999, TaskUpdate(status="done"), self.db, self.jho)
        self.assertEqual(missing.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
