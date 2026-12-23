"""Reports about task lists."""

from sqlmodel import Session, select

from app.models import ListSummary, OldestTask, SummaryStatus, Task


def summary_status(total: int, completed: int) -> SummaryStatus:
    if total == 0:
        return "empty"
    if completed == total:
        return "done"
    if completed == 0:
        return "not_started"
    return "in_progress"


def build_list_summary(session: Session, list_id: int) -> ListSummary:
    tasks = session.exec(select(Task).where(Task.list_id == list_id)).all()
    open_tasks = [task for task in tasks if not task.completed]
    total = len(tasks)
    completed = total - len(open_tasks)
    # min() keeps the first of equal values, so ties go to the earliest task, as before.
    oldest = min(open_tasks, key=lambda task: task.created_at, default=None)
    return ListSummary(
        list_id=list_id,
        total=total,
        completed=completed,
        open=len(open_tasks),
        percent_complete=round(completed / total * 100, 1) if total else 0.0,
        oldest_open_task=(
            OldestTask(id=oldest.id, title=oldest.title)
            if oldest is not None and oldest.id is not None
            else None
        ),
        status=summary_status(total, completed),
    )
