"""one quiz answer per user per question

Keeps each user's first answer to a question and drops later repeats, then adds a
unique constraint so only the first answer can ever count toward progress.

Revision ID: a7e3d9c1b5f2
Revises: c4d8e2f1a7b3
Create Date: 2026-12-20 00:10:00.000000

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'a7e3d9c1b5f2'
down_revision: Union[str, None] = 'c4d8e2f1a7b3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Before this change every retake was saved; keep only the first (lowest id).
    op.execute(
        "DELETE FROM quiz_answers WHERE id NOT IN "
        "(SELECT first_id FROM (SELECT MIN(id) AS first_id FROM quiz_answers "
        "GROUP BY user_id, question_id) AS firsts)"
    )
    # batch mode so this also works on SQLite (backend/dev.db).
    with op.batch_alter_table('quiz_answers') as batch:
        batch.create_unique_constraint('uq_quiz_answers_user_question', ['user_id', 'question_id'])


def downgrade() -> None:
    with op.batch_alter_table('quiz_answers') as batch:
        batch.drop_constraint('uq_quiz_answers_user_question', type_='unique')