"""Endpoints for task lists."""

from typing import Any

from fastapi import APIRouter, Response
from sqlmodel import col, select

from app.database import SessionDep
from app.errors import NotFoundError
from app.models import (
    Task,
    TaskList,
    TaskListCreate,
    TaskListRead,
    TaskListUpdate,
    TaskListWithCounts,
)
from app.reports import build_list_summary

router = APIRouter(prefix="/lists", tags=["lists"])


def get_list_or_404(session: SessionDep, list_id: int) -> TaskList:
    task_list = session.get(TaskList, list_id)
    if task_list is None:
        raise NotFoundError(f"List {list_id} not found.")
    return task_list


@router.get("", response_model=list[TaskListWithCounts])
def list_lists(session: SessionDep, include_archived: bool = False) -> list[TaskListWithCounts]:
    query = select(TaskList).order_by(col(TaskList.id))
    if not include_archived:
        query = query.where(col(TaskList.archived).is_(False))
    results = []
    for task_list in session.exec(query).all():
        tasks = session.exec(select(Task).where(Task.list_id == task_list.id)).all()
        results.append(
            TaskListWithCounts(
                **task_list.model_dump(),
                task_count=len(tasks),
                open_count=len([t for t in tasks if not t.completed]),
            )
        )
    return results


@router.post("", response_model=TaskListRead, status_code=201)
def create_list(payload: TaskListCreate, session: SessionDep) -> TaskList:
    task_list = TaskList.model_validate(payload)
    session.add(task_list)
    session.commit()
    session.refresh(task_list)
    return task_list


@router.get("/{list_id}", response_model=TaskListRead)
def get_list(list_id: int, session: SessionDep) -> TaskList:
    return get_list_or_404(session, list_id)


@router.patch("/{list_id}", response_model=TaskListRead)
def update_list(list_id: int, payload: TaskListUpdate, session: SessionDep) -> TaskList:
    task_list = get_list_or_404(session, list_id)
    if payload.name is not None:
        task_list.name = payload.name
    session.add(task_list)
    session.commit()
    session.refresh(task_list)
    return task_list


@router.delete("/{list_id}", status_code=204)
def delete_list(list_id: int, session: SessionDep) -> Response:
    task_list = get_list_or_404(session, list_id)
    session.delete(task_list)
    session.commit()
    return Response(status_code=204)


def set_archived(session: SessionDep, list_id: int, archived: bool) -> TaskList:
    task_list = get_list_or_404(session, list_id)
    task_list.archived = archived
    session.add(task_list)
    session.commit()
    session.refresh(task_list)
    return task_list


@router.post("/{list_id}/archive", response_model=TaskListRead)
def archive_list(list_id: int, session: SessionDep) -> TaskList:
    return set_archived(session, list_id, archived=True)


@router.post("/{list_id}/unarchive", response_model=TaskListRead)
def unarchive_list(list_id: int, session: SessionDep) -> TaskList:
    return set_archived(session, list_id, archived=False)


@router.get("/{list_id}/summary")
def get_list_summary(list_id: int, session: SessionDep) -> dict[str, Any]:
    get_list_or_404(session, list_id)
    return build_list_summary(session, list_id)
