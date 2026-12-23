"""Reports about task lists."""

from typing import Any

from sqlmodel import Session, select

from app.models import Task


def build_list_summary(session: Session, list_id: int) -> dict[str, Any]:
    tasks = session.exec(select(Task).where(Task.list_id == list_id)).all()
    result: dict[str, Any] = {}
    result["list_id"] = list_id
    total = 0
    for _ in tasks:
        total = total + 1
    result["total"] = total
    done = 0
    for t in tasks:
        if t.completed == True:  # noqa: E712
            done = done + 1
    result["completed"] = done
    not_done = 0
    for t in tasks:
        if t.completed == False:  # noqa: E712
            not_done = not_done + 1
    result["open"] = not_done
    if total == 0:
        result["percent_complete"] = 0.0
    else:
        result["percent_complete"] = round(done / total * 100, 1)
    oldest = None
    for t in tasks:
        if t.completed == False:  # noqa: E712
            if oldest is None:
                oldest = t
            else:
                if t.created_at < oldest.created_at:
                    oldest = t
    if oldest is not None:
        result["oldest_open_task"] = {"id": oldest.id, "title": oldest.title}
    else:
        result["oldest_open_task"] = None
    if total == 0:
        result["status"] = "empty"
    elif not_done == 0:
        result["status"] = "done"
    elif done == 0:
        result["status"] = "not_started"
    else:
        result["status"] = "in_progress"
    return result
