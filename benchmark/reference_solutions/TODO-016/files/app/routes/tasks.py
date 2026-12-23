"""Endpoints for tasks."""

from typing import Any, cast

from fastapi import APIRouter, Response
from sqlalchemy.orm import QueryableAttribute, selectinload
from sqlmodel import col, select

from app.database import SessionDep
from app.errors import NotFoundError
from app.models import (
    Tag,
    TagAttach,
    Task,
    TaskCreate,
    TaskList,
    TaskRead,
    TaskTagLink,
    TaskUpdate,
    utcnow,
)

router = APIRouter(prefix="/tasks", tags=["tasks"])

# SQLModel types `Task.tags` as list[Tag]; at class level it is really a relationship
# attribute, which is what selectinload needs (loads all tags in one extra query).
TASK_TAGS = cast(QueryableAttribute[Any], Task.tags)


def to_read(task: Task) -> TaskRead:
    return TaskRead(**task.model_dump(), tags=sorted(tag.name for tag in task.tags))


def get_task_or_404(session: SessionDep, task_id: int) -> Task:
    task = session.get(Task, task_id)
    if task is None:
        raise NotFoundError(f"Task {task_id} not found.")
    return task


def get_tag_or_404(session: SessionDep, tag_id: int) -> Tag:
    tag = session.get(Tag, tag_id)
    if tag is None:
        raise NotFoundError(f"Tag {tag_id} not found.")
    return tag


def ensure_list_exists(session: SessionDep, list_id: int) -> None:
    if session.get(TaskList, list_id) is None:
        raise NotFoundError(f"List {list_id} not found.")


@router.get("", response_model=list[TaskRead])
def list_tasks(
    session: SessionDep,
    list_id: int | None = None,
    completed: bool | None = None,
    tag: str | None = None,
) -> list[TaskRead]:
    query = select(Task).options(selectinload(TASK_TAGS)).order_by(col(Task.id))
    if list_id is not None:
        query = query.where(Task.list_id == list_id)
    if completed is not None:
        query = query.where(Task.completed == completed)
    if tag is not None:
        tagged = (
            select(TaskTagLink.task_id)
            .join(Tag, col(Tag.id) == col(TaskTagLink.tag_id))
            .where(Tag.name == tag)
        )
        query = query.where(col(Task.id).in_(tagged))
    return [to_read(task) for task in session.exec(query).all()]


@router.post("", response_model=TaskRead, status_code=201)
def create_task(payload: TaskCreate, session: SessionDep) -> TaskRead:
    ensure_list_exists(session, payload.list_id)
    task = Task.model_validate(payload)
    session.add(task)
    session.commit()
    session.refresh(task)
    return to_read(task)


@router.get("/{task_id}", response_model=TaskRead)
def get_task(task_id: int, session: SessionDep) -> TaskRead:
    return to_read(get_task_or_404(session, task_id))


@router.patch("/{task_id}", response_model=TaskRead)
def update_task(task_id: int, payload: TaskUpdate, session: SessionDep) -> TaskRead:
    task = get_task_or_404(session, task_id)
    if payload.title is not None:
        task.title = payload.title
    if payload.description is not None:
        task.description = payload.description
    if payload.completed:
        task.completed = payload.completed
    if payload.list_id is not None:
        ensure_list_exists(session, payload.list_id)
        task.list_id = payload.list_id
    task.updated_at = utcnow()
    session.add(task)
    session.commit()
    session.refresh(task)
    return to_read(task)


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int, session: SessionDep) -> Response:
    task = get_task_or_404(session, task_id)
    session.delete(task)
    session.commit()
    return Response(status_code=204)


@router.post("/{task_id}/tags", status_code=204)
def attach_tag(task_id: int, payload: TagAttach, session: SessionDep) -> Response:
    task = get_task_or_404(session, task_id)
    tag = get_tag_or_404(session, payload.tag_id)
    if tag not in task.tags:
        task.tags.append(tag)
        session.add(task)
        session.commit()
    return Response(status_code=204)


@router.delete("/{task_id}/tags/{tag_id}", status_code=204)
def detach_tag(task_id: int, tag_id: int, session: SessionDep) -> Response:
    task = get_task_or_404(session, task_id)
    tag = get_tag_or_404(session, tag_id)
    if tag in task.tags:
        task.tags.remove(tag)
        session.add(task)
        session.commit()
    return Response(status_code=204)
