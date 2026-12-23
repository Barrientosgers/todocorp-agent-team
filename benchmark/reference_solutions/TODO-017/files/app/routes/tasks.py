"""Endpoints for tasks."""

from fastapi import APIRouter, Response
from sqlmodel import col, select

from app.database import SessionDep
from app.errors import ConflictError, NotFoundError
from app.models import Task, TaskCreate, TaskList, TaskRead, TaskUpdate, utcnow

router = APIRouter(prefix="/tasks", tags=["tasks"])


def get_task_or_404(session: SessionDep, task_id: int) -> Task:
    task = session.get(Task, task_id)
    if task is None:
        raise NotFoundError(f"Task {task_id} not found.")
    return task


def ensure_list_accepts_tasks(session: SessionDep, list_id: int) -> None:
    task_list = session.get(TaskList, list_id)
    if task_list is None:
        raise NotFoundError(f"List {list_id} not found.")
    if task_list.archived:
        raise ConflictError(f"List {list_id} is archived.")


@router.get("", response_model=list[TaskRead])
def list_tasks(
    session: SessionDep, list_id: int | None = None, completed: bool | None = None
) -> list[Task]:
    query = select(Task).order_by(col(Task.id))
    if list_id is not None:
        query = query.where(Task.list_id == list_id)
    if completed is not None:
        query = query.where(Task.completed == completed)
    return list(session.exec(query).all())


@router.post("", response_model=TaskRead, status_code=201)
def create_task(payload: TaskCreate, session: SessionDep) -> Task:
    ensure_list_accepts_tasks(session, payload.list_id)
    task = Task.model_validate(payload)
    session.add(task)
    session.commit()
    session.refresh(task)
    return task


@router.get("/{task_id}", response_model=TaskRead)
def get_task(task_id: int, session: SessionDep) -> Task:
    return get_task_or_404(session, task_id)


@router.patch("/{task_id}", response_model=TaskRead)
def update_task(task_id: int, payload: TaskUpdate, session: SessionDep) -> Task:
    task = get_task_or_404(session, task_id)
    if payload.title is not None:
        task.title = payload.title
    if payload.description is not None:
        task.description = payload.description
    if payload.completed:
        task.completed = payload.completed
    if payload.list_id is not None:
        ensure_list_accepts_tasks(session, payload.list_id)
        task.list_id = payload.list_id
    task.updated_at = utcnow()
    session.add(task)
    session.commit()
    session.refresh(task)
    return task


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int, session: SessionDep) -> Response:
    task = get_task_or_404(session, task_id)
    session.delete(task)
    session.commit()
    return Response(status_code=204)
