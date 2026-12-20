from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.task import Task
from backend.models.user import User
from backend.schemas.tasks import TaskCreate, TaskOut, TaskUpdate
from backend.schemas.user import UserPublic
from backend.security import get_current_user

router = APIRouter()


def _task_out(task: Task) -> TaskOut:
    return TaskOut(
        id=task.id,
        title=task.title,
        status=task.status,
        author=UserPublic.model_validate(task.author),
        assignee=UserPublic.model_validate(task.assignee) if task.assignee else None,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


def _assignee_or_400(db: Session, user_id: str) -> User:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=400, detail="Assignee not found")
    return user


@router.get("", response_model=list[TaskOut])
def list_tasks(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    tasks = db.query(Task).order_by(Task.created_at.desc(), Task.id.desc()).all()
    return [_task_out(task) for task in tasks]


@router.post("", response_model=TaskOut, status_code=201)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    assignee = current_user
    if payload.assignee is not None:
        assignee = _assignee_or_400(db, payload.assignee)
    task = Task(
        title=payload.title,
        status=payload.status,
        author_id=current_user.id,
        assignee_id=assignee.id,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return _task_out(task)


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    changes = payload.model_dump(exclude_unset=True)
    for field in ("title", "status"):
        if changes.get(field) is None:
            changes.pop(field, None)
    if changes.get("assignee") is not None:
        _assignee_or_400(db, changes["assignee"])

    for field, value in changes.items():
        if field == "assignee":
            task.assignee_id = value
        else:
            setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return _task_out(task)
