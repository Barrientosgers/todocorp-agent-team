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
    utcnow,
)
from app.reports import build_list_summary

router = APIRouter(prefix="/lists", tags=["lists"])


def get_list_or_404(session: SessionDep, list_id: int) -> TaskList:
    task_list = session.get(TaskList, list_id)
    if task_list is None:
        raise NotFoundError(f"List {list_id} not found.")
    return task_list


@router.get("", response_model=list[TaskListWithCounts])
def list_lists(session: SessionDep) -> list[TaskListWithCounts]:
    results = []
    for task_list in session.exec(select(TaskList).order_by(col(TaskList.id))).all():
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


@router.post("/{list_id}/complete-all")
def complete_all_tasks(list_id: int, session: SessionDep) -> dict[str, int]:
    get_list_or_404(session, list_id)
    open_tasks = session.exec(
        select(Task).where(Task.list_id == list_id, col(Task.completed).is_(False))
    ).all()
    now = utcnow()
    for task in open_tasks:
        task.completed = True
        task.updated_at = now
        session.add(task)
    session.commit()
    return {"list_id": list_id, "completed": len(open_tasks)}


@router.get("/{list_id}/summary")
def get_list_summary(list_id: int, session: SessionDep) -> dict[str, Any]:
    get_list_or_404(session, list_id)
    return build_list_summary(session, list_id)
